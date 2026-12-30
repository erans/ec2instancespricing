#!/usr/bin/env python
#
# Copyright (c) 2012 Eran Sandler (eran@sandler.co.il),  http://eran.sandler.co.il,  http://forecastcloudy.net
#
# Permission is hereby granted, free of charge, to any person obtaining
# a copy of this software and associated documentation files (the
# "Software"), to deal in the Software without restriction, including
# without limitation the rights to use, copy, modify, merge, publish,
# distribute, sublicense, and/or sell copies of the Software, and to
# permit persons to whom the Software is furnished to do so, subject to
# the following conditions:
#
# The above copyright notice and this permission notice shall be
# included in all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
# EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
# MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
# NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE
# LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION
# OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION
# WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
#
from __future__ import print_function

try:
    import urllib.request as urllib2
except ImportError:
    import urllib2

import datetime
import re

import tokenize
import token
import json

try:
    from StringIO import StringIO
except ImportError:
    from io import StringIO


def fixup_js_literal_with_comments(in_text):
    """ Same as fixLazyJson but removing comments as well
    """
    result = []
    tokengen = tokenize.generate_tokens(StringIO(in_text).readline)

    sline_comment = False
    mline_comment = False
    last_token = ''

    for tokid, tokval, _, _, _ in tokengen:
        # ignore single line and multi line comments
        if sline_comment:
            if (tokid == token.NEWLINE) or (tokid == tokenize.NL):
                sline_comment = False
            continue

        # ignore multi line comments
        if mline_comment:
            if (last_token == '*') and (tokval == '/'):
                mline_comment = False
            last_token = tokval
            continue

        # fix unquoted strings
        if tokid == token.NAME:
            if tokval not in ['true', 'false', 'null', '-Infinity', 'Infinity', 'NaN']:
                tokid = token.STRING
                tokval = u'"%s"' % tokval

        # fix single-quoted strings
        elif tokid == token.STRING:
            if tokval.startswith ("'"):
                tokval = u'"%s"' % tokval[1:-1].replace ('"', '\\"')

        # remove invalid commas
        elif (tokid == token.OP) and ((tokval == '}') or (tokval == ']')):
            if (len(result) > 0) and (result[-1][1] == ','):
                result.pop()

        # detect single-line comments
        elif tokval == "//":
            sline_comment = True
            continue

        # detect multiline comments
        elif (last_token == '/') and (tokval == '*'):
            result.pop()  # remove previous token
            mline_comment = True
            continue

        result.append((tokid, tokval))
        last_token = tokval

    return tokenize.untokenize(result)

OUTPUT_PRICE_TYPES = [
    "elb",
    "ondemand",
    "reserved",
    "spot",
    "spotordemand",
    "emr",
    "all"
]

OUTPUT_FIELD_NAMES = [
    "region",
    "type",
    "os",
    "price",
    "utilization",
    "term",
    "upfront/perGB"
]

OUTPUT_FORMATS = [
    "json",
    "table",
    "csv",
    "line",
    "statsd"
]

EC2_REGIONS = [
    "us-east-1",
    "us-east-2",
    "us-gov-west-1",
    "us-gov-east-1",
    "us-west-1",
    "us-west-2",
    "us-west-2-lax-1a",
    "eu-west-1",
    "eu-central-1",
    "eu-south-1",
    "ap-southeast-1",
    "ap-southeast-2",
    "ap-southeast-3",
    "ap-northeast-1",
    "ap-northeast-2",
    "ap-east-1",
    "sa-east-1",
    "ap-south-1",
    "ca-central-1",
    "eu-north-1",
    "eu-west-2",
    "ap-northeast-3",
    "eu-west-3",
    "me-south-1",
    "af-south-1",
]

EC2_INSTANCE_TYPES_PATTERN = {
    "t*.nano": "t\d\.nano",
    "t*.micro": "t\d\.micro",
    "t*.small": "t\d\.small",
    "t*.medium": "t\d\.medium",
    "t*.large": "t\d\.large",

    "m*.small": "m\d\.small",
    "m*.medium": "m\d\.medium",
    "m*.large": "m\d\.large",
    "m*.xlarge": "m\d\.xlarge",
    "m*.2xlarge": "m\d\.2xlarge",
    "m*.4xlarge": "m\d\.4xlarge",
    "m*.10xlarge": "m\d\.10xlarge",

    "c*.medium": "c\d\.medium",
    "c*.large": "c\d\.large",
    "c*.xlarge": "c\d\.xlarge",
    "c*.2xlarge": "c\d\.2xlarge",
    "c*.4xlarge": "c\d\.4xlarge",
    "c*.8xlarge": "c\d\.8xlarge",

    "p*.2xlarge": "c\d\.2xlarge",
    "p*.8xlarge": "c\d\.8xlarge",
    "p*.16xlarge": "c\d\.16xlarge",
    "p3d*.24xlarge": "c\d\.24xlarge",
}

EC2_INSTANCE_TYPES = [
    "t1.micro",

    "t2.nano",
    "t2.micro",
    "t2.small",
    "t2.medium",
    "t2.large",

    "m1.small",
    "m1.medium",
    "m1.large",
    "m1.xlarge",

    "m2.xlarge",
    "m2.2xlarge",
    "m2.4xlarge",

    "m3.medium",
    "m3.large",
    "m3.xlarge",
    "m3.2xlarge",

    "m4.large",
    "m4.xlarge",
    "m4.2xlarge",
    "m4.4xlarge",
    "m4.10xlarge",

    "c1.medium",
    "c1.xlarge",

    "c3.large",
    "c3.xlarge",
    "c3.2xlarge",
    "c3.4xlarge",
    "c3.8xlarge",

    "c4.large",
    "c4.xlarge",
    "c4.2xlarge",
    "c4.4xlarge",
    "c4.8xlarge"

    "cc2.8xlarge",
    "cg1.4xlarge",
    "cr1.8xlarge",
    "hi1.4xlarge",
    "hs1.8xlarge",

    "g2.2xlarge",
    "g2.8xlarge",

    "r3.large",
    "r3.xlarge",
    "r3.2xlarge",
    "r3.4xlarge",
    "r3.8xlarge",

    "i2.xlarge",
    "i2.2xlarge",
    "i2.4xlarge",
    "i2.8xlarge",

    "i3.large",
    "i3.xlarge",
    "i3.2xlarge",
    "i3.4xlarge",
    "i3.8xlarge",
    "i3.16xlarge",

    "d2.xlarge",
    "d2.2xlarge",
    "d2.4xlarge",
    "d2.8xlarge",

    "x1.32xlarge",

    "p2.xlarge",
    "p2.8xlarge",
    "p2.16xlarge",

    "p3.2xlarge",
    "p3.8xlarge",
    "p3.16xlarge",
    "p3dn.24xlarge"
]

EC2_OS_TYPES = [
    "linux",       # api platform name = "linux"
    "mswin",       # api platform name = "windows"
    "rhel",        # api platform name = ""
    "sles",        # api platform name = ""
    "mswinSQL",    # api platform name = "windows"
    "mswinSQLWeb", # api platform name = "windows"
    "mswinSQLEnterprise", # api platform name = "windows"
]

JSON_NAME_TO_EC2_REGIONS_API = {
    "us-east": "us-east-1",
    "us-east-1": "us-east-1",
    "us-east-2": "us-east-2",

    "us-west": "us-west-1",
    "us-west-1": "us-west-1",

    "us-west-2": "us-west-2",
    "us-west-2-lax-1a": "us-west-2-lax-1a",

    "eu-ireland": "eu-west-1",
    "eu-west-1": "eu-west-1",
    "eu-north-1": "eu-north-1",
    "eu-central-1": "eu-central-1",
    "eu-south-1": "eu-south-1",

    "apac-sin": "ap-southeast-1",
    "ap-southeast-1": "ap-southeast-1",
    "ap-east-1": "ap-east-1",

    "ap-southeast-2": "ap-southeast-2",
    "ap-southeast-3": "ap-southeast-3",
    "apac-syd": "ap-southeast-2",

    "apac-tokyo": "ap-northeast-1",
    "apac-seoul": "ap-northeast-2",
    "ap-northeast-1": "ap-northeast-1",
    "ap-northeast-2": "ap-northeast-2",
    "sa-east-1": "sa-east-1",

    "us-gov-west-1": "us-gov-west-1",
    "us-gov-east-1": "us-gov-east-1",

    "ap-south-1": "ap-south-1",
    "ca-central-1" : "ca-central-1",
    "eu-west-2" : "eu-west-2",
    "ap-northeast-3": "ap-northeast-3",
    "eu-west-3" : "eu-west-3",
    "me-south-1": "me-south-1",
    "af-south-1": "af-south-1"
}

EC2_REGIONS_API_TO_JSON_NAME = {
    "us-east-1": "us-east",
    "us-east-2": "us-east-2",
    "us-west-1": "us-west",
    "us-west-2": "us-west-2",
    "eu-west-1": "eu-ireland",
    "eu-central-1": "eu-central-1",
    "eu-west-2" : "eu-west-2",
    "ap-southeast-1": "apac-sin",
    "ap-southeast-2": "apac-syd",
    "ap-northeast-1": "apac-tokyo",
    "ap-northeast-2": "apac-seoul",
    "sa-east-1": "sa-east-1",
    "us-gov-west-1": "us-gov-west-1",
    "ca-central-1" : "ca-central-1",
    "ap-northeast-3": "apac-osaka",
    "eu-west-2" : "eu-west-3"
}

INSTANCES_SPOT_INSTANCE_URL = "http://spot-price.s3.amazonaws.com/spot.js"

INSTANCES_ON_DEMAND_LINUX_URL = "http://a0.awsstatic.com/pricing/1/ec2/linux-od.min.js"
INSTANCES_ON_DEMAND_RHEL_URL = "http://a0.awsstatic.com/pricing/1/ec2/rhel-od.min.js"
INSTANCES_ON_DEMAND_SLES_URL = "http://a0.awsstatic.com/pricing/1/ec2/sles-od.min.js"
INSTANCES_ON_DEMAND_WINDOWS_URL = "http://a0.awsstatic.com/pricing/1/ec2/mswin-od.min.js"
INSTANCES_ON_DEMAND_WINSQL_URL = "http://a0.awsstatic.com/pricing/1/ec2/mswinSQL-od.min.js"
INSTANCES_ON_DEMAND_WINSQLWEB_URL = "http://a0.awsstatic.com/pricing/1/ec2/mswinSQLWeb-od.min.js"
INSTANCES_ON_DEMAND_WINSQLENTERPRISE_URL = "https://a0.awsstatic.com/pricing/1/ec2/mswinSQLEnterprise-od.min.js"
INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_LINUX_URL = "https://a0.awsstatic.com/pricing/1/ec2/previous-generation/linux-od.min.js"
INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_RHEL_URL = "https://a0.awsstatic.com/pricing/1/ec2/previous-generation/rhel-od.min.js"
INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_SLES_URL = "https://a0.awsstatic.com/pricing/1/ec2/previous-generation/sles-od.min.js"
INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_WINDOWS_URL = "https://a0.awsstatic.com/pricing/1/ec2/previous-generation/mswin-od.min.js"
INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_WINSQL_URL = "https://a0.awsstatic.com/pricing/1/ec2/previous-generation/mswinSQL-od.min.js"
INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_WINSQLWEB_URL = "https://a0.awsstatic.com/pricing/1/ec2/previous-generation/mswinSQLWeb-od.min.js"
INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_WINSQLENTERPRISE_URL = "https://a0.awsstatic.com/pricing/1/ec2/previous-generation/mswinSQLEnterprise-od.min.js"
INSTANCES_RESERVED_LINUX_URL = "https://a0.awsstatic.com/pricing/1/ec2/ri-v2/linux-unix-shared.min.js"
INSTANCES_RESERVED_RHEL_URL = "https://a0.awsstatic.com/pricing/1/ec2/ri-v2/red-hat-enterprise-linux-shared.min.js"
INSTANCES_RESERVED_SLES_URL = "https://a0.awsstatic.com/pricing/1/ec2/ri-v2/suse-linux-shared.min.js"
INSTANCES_RESERVED_WINDOWS_URL = "https://a0.awsstatic.com/pricing/1/ec2/ri-v2/windows-shared.min.js"
INSTANCES_RESERVED_WINSQL_URL = "https://a0.awsstatic.com/pricing/1/ec2/ri-v2/windows-with-sql-server-standard-shared.min.js"
INSTANCES_RESERVED_WINSQLWEB_URL = "https://a0.awsstatic.com/pricing/1/ec2/ri-v2/windows-with-sql-server-web-shared.min.js"
INSTANCES_RESERVED_WINSQLENTERPRISE_URL = "https://a0.awsstatic.com/pricing/1/ec2/ri-v2/windows-with-sql-server-enterprise-shared.min.js"
INSTANCES_RESERVED_PREVIOUS_GENERATION_LINUX_URL = "https://a0.awsstatic.com/pricing/1/ec2/previous-generation/ri-v2/linux-unix-shared.min.js"
INSTANCES_RESERVED_PREVIOUS_GENERATION_RHEL_URL = "https://a0.awsstatic.com/pricing/1/ec2/previous-generation/ri-v2/red-hat-enterprise-linux-shared.min.js"
INSTANCES_RESERVED_PREVIOUS_GENERATION_SLES_URL = "https://a0.awsstatic.com/pricing/1/ec2/previous-generation/ri-v2/suse-linux-shared.min.js"
INSTANCES_RESERVED_PREVIOUS_GENERATION_WINDOWS_URL = "https://a0.awsstatic.com/pricing/1/ec2/previous-generation/ri-v2/windows-shared.min.js"
INSTANCES_RESERVED_PREVIOUS_GENERATION_WINSQL_URL = "https://a0.awsstatic.com/pricing/1/ec2/previous-generation/ri-v2/windows-with-sql-server-standard-shared.min.js"
INSTANCES_RESERVED_PREVIOUS_GENERATION_WINSQLWEB_URL = "https://a0.awsstatic.com/pricing/1/ec2/previous-generation/ri-v2/windows-with-sql-server-web-shared.min.js"
INSTANCES_RESERVED_PREVIOUS_GENERATION_WINSQLENTERPRISE_URL = "https://a0.awsstatic.com/pricing/1/ec2/previous-generation/ri-v2/windows-with-sql-server-enterprise-shared.min.js"
INSTANCES_USED_BY_EMR_URL = "http://a0.awsstatic.com/pricing/1/emr/pricing-emr.min.js"

INSTANCES_ELB_URL = "http://a0.awsstatic.com/pricing/1/ec2/pricing-elb.min.js"

INSTANCES_ONDEMAND_OS_TYPE_BY_URL = {
    INSTANCES_ON_DEMAND_LINUX_URL: "linux",
    INSTANCES_ON_DEMAND_RHEL_URL: "rhel",
    INSTANCES_ON_DEMAND_SLES_URL: "sles",
    INSTANCES_ON_DEMAND_WINDOWS_URL: "mswin",
    INSTANCES_ON_DEMAND_WINSQL_URL: "mswinSQL",
    INSTANCES_ON_DEMAND_WINSQLWEB_URL: "mswinSQLWeb",
    INSTANCES_ON_DEMAND_WINSQLENTERPRISE_URL: "mswinSQLEnterprise",
    INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_LINUX_URL: "linux",
    INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_RHEL_URL: "rhel",
    INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_SLES_URL: "sles",
    INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_WINDOWS_URL: "mswin",
    INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_WINSQL_URL: "mswinSQL",
    INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_WINSQLWEB_URL: "mswinSQLWeb",
    INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_WINSQLENTERPRISE_URL: "mswinSQLEnterprise",
}

INSTANCES_RESERVED_OS_TYPE_BY_URL = {
    INSTANCES_RESERVED_LINUX_URL: "linux",
    INSTANCES_RESERVED_RHEL_URL: "rhel",
    INSTANCES_RESERVED_SLES_URL: "sles",
    INSTANCES_RESERVED_WINDOWS_URL: "mswin",
    INSTANCES_RESERVED_WINSQL_URL: "mswinSQL",
    INSTANCES_RESERVED_WINSQLWEB_URL: "mswinSQLWeb",
    INSTANCES_RESERVED_WINSQLENTERPRISE_URL: "mswinSQLEnterprise",
    INSTANCES_RESERVED_PREVIOUS_GENERATION_LINUX_URL: "linux",
    INSTANCES_RESERVED_PREVIOUS_GENERATION_RHEL_URL: "rhel",
    INSTANCES_RESERVED_PREVIOUS_GENERATION_SLES_URL: "sles",
    INSTANCES_RESERVED_PREVIOUS_GENERATION_WINDOWS_URL: "mswin",
    INSTANCES_RESERVED_PREVIOUS_GENERATION_WINSQL_URL: "mswinSQL",
    INSTANCES_RESERVED_PREVIOUS_GENERATION_WINSQLWEB_URL: "mswinSQLWeb",
    INSTANCES_RESERVED_PREVIOUS_GENERATION_WINSQLENTERPRISE_URL: "mswinSQLEnterprise",
}

RESERVED_PURCHASE_OPTION_TO_UTILIZATION = {
    "noUpfront": "light",
    "partialUpfront": "medium",
    "allUpfront": "heavy",
}

RESERVED_UTILIZATION_ORDER = ["light", "medium", "heavy"]

DEFAULT_CURRENCY = "USD"


class ResultsCacheBase(object):
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(ResultsCacheBase, cls).__new__(cls, *args, **kwargs)

        return cls._instance

    def get(self, key):
        pass

    def set(self, key, value):
        pass


class SimpleResultsCache(ResultsCacheBase):
    _cache = {}

    def get(self, key):
        if key in self._cache:
            return self._cache[key]

        return None

    def set(self, key, value):
        self._cache[key] = value


class TimeBasedResultsCache(ResultsCacheBase):
    _cache = {}
    _cache_expiration = {}

    # If you wish to chance this expiration use the following (a bit ugly) code:
    #
    # TimeBasedResultsCache()._default_expiration_in_seconds = 86400 # 1 day
    #
    # Since all cache classes inherit from ResultsCacheBase and are singletons that should set it correctly.
    #
    _default_expiration_in_seconds = 3600 # 1 hour

    def get(self, key):
        if key not in self._cache or key not in self._cache_expiration:
            return None

        # If key has expired return None
        if self._cache_expiration[key] < datetime.datetime.utcnow():
            if key in self._cache: del self._cache[key]
            if key in self._cache_expiration: del self._cache_expiration[key]

            return None

        return self._cache[key]

    def set(self, key, value):
        self._cache[key] = value
        self._cache_expiration[key] = datetime.datetime.utcnow() + datetime.timedelta(seconds=self._default_expiration_in_seconds)


def _load_data(url, use_cache=False, cache_class=SimpleResultsCache):
    cache_object = None
    if use_cache:
        cache_object = cache_class()
        result = cache_object.get(url)
        if result is not None:
            return result

    f = urllib2.urlopen(url)
    request = f.read()

    if isinstance(request, bytes):
        request = request.decode('utf8')

    # strip non JSON data from response (comments, callback wrapper)
    if request.lstrip().startswith('/*'):
        request = request[request.index('*/') + 2:]
    modified_request = fixup_js_literal_with_comments(request)
    modified_request = modified_request[modified_request.index('{'):modified_request.rindex('}') + 1]
    obj = json.loads(modified_request)

    # demjson is horribly slow
    #obj = demjson.decode(modified_request)

    if use_cache:
        cache_object.set(url, obj)

    return obj


PRICE_LIST_OS_TYPES = {
    "linux": ("Linux", "NA"),
    "rhel": ("RHEL", "NA"),
    "sles": ("SUSE", "NA"),
    "mswin": ("Windows", "NA"),
    "mswinSQL": ("Windows", "SQL Std"),
    "mswinSQLWeb": ("Windows", "SQL Web"),
    "mswinSQLEnterprise": ("Windows", "SQL Ent"),
}
PRICE_LIST_OS_TYPE_REVERSE = dict((v, k) for k, v in PRICE_LIST_OS_TYPES.items())
PRICE_LIST_PURCHASE_OPTION_TO_UTILIZATION = {
    "no upfront": "light",
    "partial upfront": "medium",
    "all upfront": "heavy",
}
PRICE_LIST_LEASE_LENGTH_TO_PRICE_KEY = {
    "1yr": "1year",
    "3yr": "3year",
}
PRICE_LIST_HOURS_PER_YEAR = 365 * 24


def _price_list_price(value):
    try:
        return float(value) if value else None
    except (TypeError, ValueError):
        return None


def _iter_price_list_products(filters):
    try:
        import boto3
    except ImportError:
        raise ImportError("boto3 is required for --source api. Install it with: pip install boto3")

    client = boto3.client("pricing", region_name="us-east-1")
    kwargs = {
        "ServiceCode": "AmazonEC2",
        "Filters": filters,
        "MaxResults": 100,
    }
    while True:
        response = client.get_products(**kwargs)
        for product in response.get("PriceList", []):
            yield product if isinstance(product, dict) else json.loads(product)
        next_token = response.get("NextToken")
        if not next_token:
            return
        kwargs["NextToken"] = next_token


def _price_list_filters(filter_region, filter_instance_type, filter_os_type):
    filters = [
        {"Type": "TERM_MATCH", "Field": "productFamily", "Value": "Compute Instance"},
        {"Type": "TERM_MATCH", "Field": "capacitystatus", "Value": "Used"},
        {"Type": "TERM_MATCH", "Field": "tenancy", "Value": "Shared"},
        {"Type": "TERM_MATCH", "Field": "licenseModel", "Value": "No License required"},
    ]
    if filter_region is not None:
        filters.append({"Type": "TERM_MATCH", "Field": "regionCode", "Value": filter_region})
    if filter_os_type is not None and filter_os_type in PRICE_LIST_OS_TYPES:
        os_name, preinstalled_sw = PRICE_LIST_OS_TYPES[filter_os_type]
        filters.append({"Type": "TERM_MATCH", "Field": "operatingSystem", "Value": os_name})
        filters.append({"Type": "TERM_MATCH", "Field": "preInstalledSw", "Value": preinstalled_sw})
    if filter_instance_type is not None:
        filters.append({"Type": "TERM_MATCH", "Field": "instanceType", "Value": filter_instance_type})
    return filters


def _price_list_ondemand_price(terms, currency):
    for term in terms.get("OnDemand", {}).values():
        for dimension in term.get("priceDimensions", {}).values():
            price = _price_list_price(dimension.get("pricePerUnit", {}).get(currency))
            if price is not None:
                return price
    return None


def _price_list_reserved_prices(terms, currency):
    reserved = {}
    for term in terms.get("Reserved", {}).values():
        term_attributes = term.get("termAttributes", {})
        if term_attributes.get("OfferingClass") != "standard":
            continue
        lease_key = PRICE_LIST_LEASE_LENGTH_TO_PRICE_KEY.get(term_attributes.get("LeaseContractLength"))
        if lease_key is None:
            continue
        utilization = PRICE_LIST_PURCHASE_OPTION_TO_UTILIZATION.get(term_attributes.get("PurchaseOption", "").lower())
        if utilization is None:
            continue
        if utilization not in reserved:
            reserved[utilization] = {
                "1year": {"hourly": None, "upfront_perGB": None},
                "3year": {"hourly": None, "upfront_perGB": None},
            }
        upfront = 0.0
        hourly = 0.0
        for dimension in term.get("priceDimensions", {}).values():
            price = _price_list_price(dimension.get("pricePerUnit", {}).get(currency))
            if price is None:
                continue
            if dimension.get("unit") == "Quantity":
                upfront = price
            elif dimension.get("unit") == "Hrs":
                hourly = price
        years = 1 if lease_key == "1year" else 3
        reserved[utilization][lease_key] = {
            "hourly": round(hourly + upfront / float(years * PRICE_LIST_HOURS_PER_YEAR), 6),
            "upfront_perGB": upfront,
        }
    return reserved


def _get_ec2_prices_from_price_list(price_type, filter_region=None, filter_instance_type=None, filter_instance_type_pattern=None, filter_os_type=None):
    currency = DEFAULT_CURRENCY
    filters = _price_list_filters(filter_region, filter_instance_type, filter_os_type)
    regions = {}
    type_pattern_re = None
    if filter_instance_type_pattern:
        type_pattern_re = re.compile(EC2_INSTANCE_TYPES_PATTERN[filter_instance_type_pattern])

    for product in _iter_price_list_products(filters):
        attributes = product.get("product", {}).get("attributes", {})
        region = attributes.get("regionCode")
        if not region:
            continue
        if filter_region is not None and region != filter_region:
            continue
        os_type = PRICE_LIST_OS_TYPE_REVERSE.get((attributes.get("operatingSystem"), attributes.get("preInstalledSw")))
        if os_type is None:
            continue
        if filter_os_type is not None and os_type != filter_os_type:
            continue
        instance_type = attributes.get("instanceType")
        if not instance_type:
            continue
        if filter_instance_type is not None and instance_type != filter_instance_type:
            continue
        if type_pattern_re is not None and type_pattern_re.match(instance_type) is None:
            continue

        region_name = JSON_NAME_TO_EC2_REGIONS_API.get(region, region)
        if region_name not in regions:
            regions[region_name] = []

        if price_type == "ondemand":
            price = _price_list_ondemand_price(product.get("terms", {}), currency)
            regions[region_name].append({
                "type": instance_type,
                "os": os_type,
                "price": price,
                "prices": {
                    "ondemand": {
                        "hourly": price,
                        "upfront_perGB": none_as_string(0)
                    }
                },
                "utilization": "ondemand"
            })
        elif price_type == "reserved":
            reserved = _price_list_reserved_prices(product.get("terms", {}), currency)
            for utilization in RESERVED_UTILIZATION_ORDER:
                if utilization in reserved:
                    regions[region_name].append({
                        "type": instance_type,
                        "os": os_type,
                        "utilization": utilization,
                        "prices": reserved[utilization]
                    })

    result_regions = [
        {"region": region_name, "instanceTypes": regions[region_name]}
        for region_name in sorted(regions.keys())
    ]
    return {
        "config": {
            "currency": currency,
            "unit": "perhr"
        },
        "regions": result_regions
    }


def get_ec2_instances_prices(urls, type, filter_region=None, filter_instance_type=None, filter_instance_type_pattern=None, filter_os_type=None, use_cache=False, cache_class=SimpleResultsCache):
    get_specific_region = (filter_region is not None)

    # spot instance JSON not using the real region names
    if type == "spot" and get_specific_region:
        filter_region = EC2_REGIONS_API_TO_JSON_NAME[filter_region]

    get_specific_instance_type = (filter_instance_type is not None)
    get_specific_os_type = (filter_os_type is not None)
    get_specific_instance_type_pattern = (filter_instance_type_pattern is not None)

    currency = DEFAULT_CURRENCY

    result_regions = []
    result = {
        "config": {
            "currency": currency,
            "unit": "perhr"
        },
        "regions": result_regions
    }

    os_type = None
    os_type_by_url = ["ondemand", "reserved"]
    utilization_type = type

    for u in urls:
        if type == "ondemand":
            os_type = INSTANCES_ONDEMAND_OS_TYPE_BY_URL[u]
        elif type == "reserved":
            os_type = INSTANCES_RESERVED_OS_TYPE_BY_URL[u]

        if (type in os_type_by_url) and get_specific_os_type and os_type != filter_os_type:
           continue

        data = _load_data(u, use_cache=use_cache, cache_class=cache_class)
        if not("config" in data and data["config"] and "regions" in data["config"] and data["config"]["regions"]): continue

        for r in data["config"]["regions"]:
            if "region" not in r or not r["region"]: continue

            if get_specific_region and filter_region != r["region"]:
                continue

            region_name = JSON_NAME_TO_EC2_REGIONS_API[r["region"]]
            instance_types = []

            types = r["instanceTypes"] if "instanceTypes" in r else r["types"] if "types" in r else None
            if types is None: continue

            for it in types:
                if "sizes" in it:
                    for s in it["sizes"]:
                        instance_size = s["size"]

                        _type = instance_size
                        if _type == "cc1.8xlarge":
                            # Fix conflict where cc1 and cc2 share the same type
                            _type = "cc2.8xlarge"

                        # Clean the "*" the appears in the r3 instance
                        if _type.find("*") > -1:
                            _type = _type.replace("*", "").strip()

                        if get_specific_instance_type and _type != filter_instance_type:
                            continue

                        if get_specific_instance_type_pattern:
                            type_pattern_re = re.compile(EC2_INSTANCE_TYPES_PATTERN[filter_instance_type_pattern])
                            if type_pattern_re.match(_type) is None:
                                continue

                        if type == "emr":
                            for price_data in s["valueColumns"]:
                                if price_data[u'name'] != 'emr':
                                    continue
                                price = None
                                try:
                                    if price_data["prices"][currency]:
                                        price = float(price_data["prices"][currency])
                                except ValueError:
                                    price = None

                                instance_types.append({
                                        "type": _type,
                                        "os": 'emr',
                                        "price": price,
                                        "prices": {
                                            type: {
                                                "hourly": price,
                                                "upfront_perGB": none_as_string(0)
                                            }
                                        },
                                        "utilization": type
                                })
                        if type == "reserved":
                            prices = {
                                "1year": {
                                    "hourly": None,
                                    "upfront_perGB": None
                                },
                                "3year": {
                                    "hourly": None,
                                    "upfront_perGB": None
                                }
                            }
                            instance_types.append({
                                "type": _type,
                                "os": os_type,
                                "utilization": utilization_type,
                                "prices": prices
                            })

                        for price_data in s["valueColumns"]:
                            price = None
                            try:
                                if price_data["prices"][currency]:
                                    price = float(price_data["prices"][currency])
                            except ValueError:
                                price = None

                            if type == "reserved":
                                if price_data["name"] == "yrTerm1":
                                    prices["1year"]["upfront_perGB"] = price
                                elif price_data["name"] == "yrTerm1Hourly":
                                    prices["1year"]["hourly"] = price
                                elif price_data["name"] == "yrTerm3":
                                    prices["3year"]["upfront_perGB"] = price
                                elif price_data["name"] == "yrTerm3Hourly":
                                    prices["3year"]["hourly"] = price
                            else:
                                if type != "spot" and price_data["name"] == "os":
                                    price_data["name"] = "test"

                                if get_specific_os_type and price_data["name"] != filter_os_type:
                                    continue

                                instance_types.append({
                                    "type": _type,
                                    "os": price_data["name"],
                                    "price": price,
                                    "prices": {
                                        type: {
                                            "hourly": price,
                                            "upfront_perGB": none_as_string(0)
                                        }
                                    },
                                    "utilization": type
                                })
                elif "values" in it:
                    assert len(it["values"]) == 2

                    perELBHour = it["values"][0]
                    GBProcessed = it["values"][1]
                    assert perELBHour["rate"] == "perELBHour"
                    assert GBProcessed["rate"] == "perGBProcessed"

                    instance_types.append({
                        "type": 'elb',
                        "os": 'elb',
                        "price": float(perELBHour["prices"][currency]),
                        "prices": {
                            "perGBProcessed": {
                                "hourly": float(perELBHour["prices"][currency]),
                                "upfront_perGB": float(GBProcessed["prices"][currency])
                            }
                        },
                        "utilization": 'elb',
                    })
                elif "terms" in it and type == "reserved":
                    _type = it["type"]

                    if _type.find("*") > -1:
                        _type = _type.replace("*", "").strip()

                    if get_specific_instance_type and _type != filter_instance_type:
                        continue

                    if get_specific_instance_type_pattern:
                        type_pattern_re = re.compile(EC2_INSTANCE_TYPES_PATTERN[filter_instance_type_pattern])
                        if type_pattern_re.match(_type) is None:
                            continue

                    reserved_prices = {}
                    for term in it["terms"]:
                        if term["term"] == "yrTerm1Standard":
                            term_key = "1year"
                        elif term["term"] == "yrTerm3Standard":
                            term_key = "3year"
                        else:
                            continue

                        for purchase_option in term["purchaseOptions"]:
                            utilization = RESERVED_PURCHASE_OPTION_TO_UTILIZATION.get(purchase_option["purchaseOption"])
                            if utilization is None:
                                continue

                            if utilization not in reserved_prices:
                                reserved_prices[utilization] = {
                                    "type": _type,
                                    "os": os_type,
                                    "utilization": utilization,
                                    "prices": {
                                        "1year": {"hourly": None, "upfront_perGB": None},
                                        "3year": {"hourly": None, "upfront_perGB": None},
                                    },
                                }

                            prices = reserved_prices[utilization]["prices"][term_key]
                            for value_column in purchase_option["valueColumns"]:
                                try:
                                    price = float(value_column["prices"][currency]) if value_column["prices"][currency] else None
                                except ValueError:
                                    price = None

                                if value_column["name"] == "upfront":
                                    prices["upfront_perGB"] = price
                                elif value_column["name"] == "effectiveHourly":
                                    prices["hourly"] = price

                    for utilization in RESERVED_UTILIZATION_ORDER:
                        if utilization in reserved_prices:
                            instance_types.append(reserved_prices[utilization])

            result_regions.append({
                "region": JSON_NAME_TO_EC2_REGIONS_API[region_name],
                "instanceTypes": instance_types
            })

    return result


def get_emr_instances_prices(filter_region=None, filter_instance_type=None, filter_instance_type_pattern=None, filter_os_type=None, use_cache=False, cache_class=SimpleResultsCache):
    urls = [
        INSTANCES_USED_BY_EMR_URL
    ]
    result = get_ec2_instances_prices(urls, "emr", filter_region, filter_instance_type, filter_instance_type_pattern, filter_os_type, use_cache, cache_class)

    return result

def get_ec2_reserved_instances_prices(filter_region=None, filter_instance_type=None, filter_instance_type_pattern=None, filter_os_type=None, use_cache=False, cache_class=SimpleResultsCache, source="legacy"):
    """ Get EC2 reserved instances prices. Results can be filtered by region """

    if source == "api":
        return _get_ec2_prices_from_price_list("reserved", filter_region, filter_instance_type, filter_instance_type_pattern, filter_os_type)

    urls = [
        INSTANCES_RESERVED_LINUX_URL,
        INSTANCES_RESERVED_RHEL_URL,
        INSTANCES_RESERVED_SLES_URL,
        INSTANCES_RESERVED_WINDOWS_URL,
        INSTANCES_RESERVED_WINSQL_URL,
        INSTANCES_RESERVED_WINSQLWEB_URL,
        INSTANCES_RESERVED_WINSQLENTERPRISE_URL,
        INSTANCES_RESERVED_PREVIOUS_GENERATION_LINUX_URL,
        INSTANCES_RESERVED_PREVIOUS_GENERATION_RHEL_URL,
        INSTANCES_RESERVED_PREVIOUS_GENERATION_SLES_URL,
        INSTANCES_RESERVED_PREVIOUS_GENERATION_WINDOWS_URL,
        INSTANCES_RESERVED_PREVIOUS_GENERATION_WINSQL_URL,
        INSTANCES_RESERVED_PREVIOUS_GENERATION_WINSQLWEB_URL,
        INSTANCES_RESERVED_PREVIOUS_GENERATION_WINSQLENTERPRISE_URL,
    ]

    result = get_ec2_instances_prices(urls, "reserved", filter_region, filter_instance_type, filter_instance_type_pattern, filter_os_type, use_cache, cache_class)

    return result


def get_ec2_ondemand_instances_prices(filter_region=None, filter_instance_type=None, filter_instance_type_pattern=None, filter_os_type=None, use_cache=False, cache_class=SimpleResultsCache, source="legacy"):
    """ Get EC2 on-demand instances prices. Results can be filtered by region """

    if source == "api":
        return _get_ec2_prices_from_price_list("ondemand", filter_region, filter_instance_type, filter_instance_type_pattern, filter_os_type)

    urls = [
        INSTANCES_ON_DEMAND_LINUX_URL,
        INSTANCES_ON_DEMAND_RHEL_URL,
        INSTANCES_ON_DEMAND_SLES_URL,
        INSTANCES_ON_DEMAND_WINDOWS_URL,
        INSTANCES_ON_DEMAND_WINSQL_URL,
        INSTANCES_ON_DEMAND_WINSQLWEB_URL,
        INSTANCES_ON_DEMAND_WINSQLENTERPRISE_URL,
        INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_LINUX_URL,
        INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_RHEL_URL,
        INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_SLES_URL,
        INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_WINDOWS_URL,
        INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_WINSQL_URL,
        INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_WINSQLWEB_URL,
        INSTANCES_ON_DEMAND_PREVIOUS_GENERATION_WINSQLENTERPRISE_URL
    ]

    result = get_ec2_instances_prices(urls, "ondemand", filter_region, filter_instance_type, filter_instance_type_pattern, filter_os_type, use_cache, cache_class)

    return result


def get_ec2_spot_instances_prices(filter_region=None, filter_instance_type=None, filter_instance_type_pattern=None, filter_os_type=None, use_cache=False, cache_class=SimpleResultsCache):
    """ Get EC2 spot instances prices. Results can be filtered by region """

    urls = [
        INSTANCES_SPOT_INSTANCE_URL
    ]

    result = get_ec2_instances_prices(urls, "spot", filter_region, filter_instance_type, filter_instance_type_pattern, filter_os_type, use_cache, cache_class)

    return result


def get_elb_instances_prices(filter_region=None, filter_instance_type=None, filter_instance_type_pattern=None, filter_os_type=None, use_cache=False, cache_class=SimpleResultsCache):

    urls = [
        INSTANCES_ELB_URL
    ]

    result = get_ec2_instances_prices(urls, "elb", filter_region, filter_instance_type, filter_instance_type_pattern, filter_os_type, use_cache, cache_class)

    return result


def _get_args(args):
    try:
        import argparse
    except ImportError:
        print("ERROR: You are running Python < 2.7. Please use pip to install argparse:   pip install argparse")

    parser = argparse.ArgumentParser(add_help=True, description="Print out the current prices of EC2 instances")
    parser.add_argument("--type", "-t", help="Show elb, ondemand, reserved, spot , spotordemand or all instances prices", choices=OUTPUT_PRICE_TYPES, default="all")
    parser.add_argument("--filter-region", "-fr", help="Filter results to a specific region", choices=EC2_REGIONS, default=None)
    parser.add_argument("--filter-type", "-ft", help="Filter results to a specific instance type", choices=EC2_INSTANCE_TYPES, default=None)
    parser.add_argument("--filter-type-pattern", "-fp", help="Filter results to a specific instance type pattern", choices=EC2_INSTANCE_TYPES_PATTERN, default=None)
    parser.add_argument("--filter-os-type", "-fo", help="Filter results to a specific os type", choices=EC2_OS_TYPES, default="linux")
    parser.add_argument("--format", "-f", choices=OUTPUT_FORMATS, help="Output format", default="table")
    parser.add_argument("--statsd-prefix", "-sp", help="Pass the prefix of the metric you want to have (Only for statsd output format)", default="statsd.ec2instancespricing.hourly")
    parser.add_argument("--source", "-s", help="Source for EC2 on-demand/reserved prices: legacy (no auth) or api (AWS Price List Query API, uses AWS credentials)", choices=["legacy", "api"], default="legacy")

    args = parser.parse_args(args=args)
    return args


def _get_data(args):
    data = {
        "config": {
            "currency": DEFAULT_CURRENCY,
            "unit": "perhr"
        },
        "regions": list()
    }

    source = getattr(args, "source", "legacy")

    if args.type == "ondemand":
        data = get_ec2_ondemand_instances_prices(args.filter_region, args.filter_type, args.filter_type_pattern, args.filter_os_type, source=source)
    elif args.type == "reserved":
        data = get_ec2_reserved_instances_prices(args.filter_region, args.filter_type, args.filter_type_pattern, args.filter_os_type, source=source)
    elif args.type == "spot":
        data = get_ec2_spot_instances_prices(args.filter_region, args.filter_type, args.filter_type_pattern, args.filter_os_type)
    elif args.type == "spotordemand":
        data = merge_instances(data, get_ec2_ondemand_instances_prices(args.filter_region, args.filter_type, args.filter_type_pattern, args.filter_os_type, source=source))
        data = merge_instances(data, get_ec2_spot_instances_prices(args.filter_region, args.filter_type, args.filter_type_pattern, args.filter_os_type))
    elif args.type == "elb":
        data = get_elb_instances_prices(args.filter_region, args.filter_type, args.filter_type_pattern, args.filter_os_type)

    elif args.type == "emr":
        data = get_emr_instances_prices(args.filter_region, args.filter_type, args.filter_type_pattern, args.filter_os_type)

    elif args.type == "all":
        data = merge_instances(data, get_ec2_ondemand_instances_prices(args.filter_region, args.filter_type, args.filter_type_pattern, args.filter_os_type, source=source))
        data = merge_instances(data, get_ec2_reserved_instances_prices(args.filter_region, args.filter_type, args.filter_type_pattern, args.filter_os_type, source=source))
        data = merge_instances(data, get_ec2_spot_instances_prices(args.filter_region, args.filter_type, args.filter_type_pattern, args.filter_os_type))
        data = merge_instances(data, get_elb_instances_prices(args.filter_region, args.filter_type, args.filter_type_pattern, args.filter_os_type))
        data = merge_instances(data, get_emr_instances_prices(args.filter_region, args.filter_type, args.filter_type_pattern, args.filter_os_type))


    # region -> type -> utilization
    regions = dict()
    for r in data["regions"]:
        if r["region"] not in regions:
            regions[r["region"]] = dict()

        for t in r["instanceTypes"]:
            if t["type"] not in regions[r["region"]]:
                regions[r["region"]][t["type"]] = dict()

            assert t["utilization"] not in regions[r["region"]][t["type"]]
            regions[r["region"]][t["type"]][t["utilization"]] = t

    return data, regions


def get_prices():
    args = _get_args([])

    _, data = _get_data(args)
    return data


def merge_instances(data, data_to_merge):
    for region in data_to_merge["regions"]:
        data["regions"].append(region)

    return data


def none_as_string(v):
    if not v:
        return ""
    else:
        return v

def sanitize_metric(m):
    return m.replace(".","_").replace("/","SLASH").replace(" ","_").replace(":","_")

if __name__ == "__main__":
    args = _get_args(None)

    if args.format == "table":
        try:
            from prettytable import PrettyTable
        except ImportError:
            print("ERROR: Please install 'prettytable' using pip:    pip install prettytable")
            raise SystemExit(1)

    data, _ = _get_data(args)

    if args.format == "json":
        print(json.dumps(data))
    else:
        if args.format == "table":
            x = PrettyTable()

            try:
                x.set_field_names(OUTPUT_FIELD_NAMES)
            except AttributeError:
                x.field_names = OUTPUT_FIELD_NAMES

            try:
                x.aligns[-1] = "l"
                x.aligns[-2] = "l"
            except AttributeError:
                x.align["price"] = "l"
                x.align["upfront_perGB"] = "l"
        else:
            x = list()
            line_format = "%s %s %s %s %s %s %s"
            if args.format == "csv":
                print(', '.join(OUTPUT_FIELD_NAMES))
                line_format = "%s,%s,%s,%s,%s,%s,%s"
            elif args.format == "statsd":
                line_format = "%s.%s.%s.%s:%s|g"


        for r in data["regions"]:
            region_name = r["region"]
            for it in r["instanceTypes"]:
                for term in it["prices"]:
                    if args.format == "csv" or args.format == "line":
                        x.append(line_format % (region_name, it["type"], it["os"], none_as_string(it["prices"][term]["hourly"]), it["utilization"], term, none_as_string(it["prices"][term]["upfront_perGB"])))
                    elif args.format == "statsd":
                        x.append(line_format % (args.statsd_prefix, sanitize_metric(region_name), term, sanitize_metric(it["type"]), none_as_string(it["prices"][term]["hourly"])))
                    else:
                        x.add_row([region_name, it["type"], it["os"], none_as_string(it["prices"][term]["hourly"]), it["utilization"], term, none_as_string(it["prices"][term]["upfront_perGB"])])

        if args.format == "csv" or args.format == "line":
            print("\n".join(x))
        elif args.format == "statsd":
            for metric in x:
                print(metric)
        else:
            print(x)

ec2instancespricing.py
======================

Written by Eran Sandler (@erans)    
http://eran.sandler.co.il    
http://forecastcloudy.net (@forecastcloudy)

ec2instancespricing.py is a quick & dirty library and a command line interface (CLI)
to get a list of all Amazon Web Services EC2 instances pricing including On-Demand, Spot and Reserved instances (in all utilization levels).

The data comes from public AWS pricing files by default, with an optional AWS Price List Query API source.

The original JSON files as published by Amazon don't contain the same values used throughout
the EC2 API. This library/cli maps the values in the JSON files to their corresponding values
used throughout the EC2 API. Such values include region names, instance type, etc.

Install from git:

    pip install git+https://github.com/erans/ec2instancespricing.git

Data can be filtered by region, instance_type, instance_type_pattern and os_type.

Supported OS/edition types:

* linux, rhel, sles, mswin, mswinSQL (SQL Standard), mswinSQLWeb (SQL Web), mswinSQLEnterprise (SQL Enterprise)

Importing this module will allow you to use:

* get_ec2_ondemand_instances_prices - to get the pricing of On-Demand instances
* get_ec2_reserved_instances_prices - to get the pricing of reserved instances (in all utilization levels)
* get_ec2_spot_instances_prices - to get the pricing of spot instances
* get_elb_instances_prices - to get the pricing of ELB instances
* get_emr_instances_prices - to get the pricing of EMR instances
* get_prices - to get all prices using the default CLI filters

Running this file will activate its CLI interface in which you can get output to your console
in a CSV, JSON, line and table formats (default is table).

Pricing sources
---------------

By default the CLI uses the legacy public pricing files (no authentication required). This
covers On-Demand (including previous-generation instances), Reserved, Spot, ELB and EMR.

To fetch EC2 On-Demand and Reserved prices from the AWS Price List Query API instead,
install the optional `api` extra (boto3) and use the `--source api` flag with standard AWS
credentials configured (environment variables, `~/.aws/credentials`, or an IAM role):

    pip install "ec2instancespricing[api]"
    ec2instancespricing.py --type ondemand --filter-region us-east-1 --filter-os-type linux --source api

The API source includes previous-generation instances and SQL Enterprise pricing. Spot is not
included in the AWS Price List API, so Spot, ELB and EMR always use the legacy public files.

CLI examples:

    ec2instancespricing.py --type ondemand --filter-region us-east-1 --filter-os-type linux --filter-type t1.micro
    ec2instancespricing.py --type reserved --filter-region us-east-1 --filter-os-type mswinSQLEnterprise --format json

To run the command line interface, you need to install:

* argparse     - if you are running Python < 2.7    
* prettytable  - to get a nice table output to your console

All of these libraries can be installed using the 'pip install' command.

There are the following types of listings:

* ondemand - listing of ondemand instance prices
* reserved - listing of reserved instance prices
* spot - listing of spot instance prices
* spotordemand - listing of spot and ondemand instance prices
* elb - listing of ELB prices
* emr - listing of EMR prices
* all - listing of ondemand, reserved, spot, elb and emr instance prices

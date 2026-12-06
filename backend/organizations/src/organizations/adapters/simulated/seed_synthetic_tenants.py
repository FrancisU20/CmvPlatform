import argparse
from collections import deque
from itertools import starmap

import boto3

from organizations.adapters.dynamodb_tenant_directory import DynamoDbTenantDirectory
from organizations.adapters.simulated.synthetic_tenants import SYNTHETIC_TENANTS
from organizations.application.provision_tenant import ProvisionTenant

DEV_TABLE_SUFFIX = "-dev-organizations"


def main() -> None:
    parser = argparse.ArgumentParser(description="Provision the synthetic DEV tenants through ProvisionTenant.")
    parser.add_argument("--table", required=True)
    parser.add_argument("--region", required=True)
    arguments = parser.parse_args()
    if not arguments.table.endswith(DEV_TABLE_SUFFIX):
        raise SystemExit("synthetic tenants are provisioned only in the DEV organizations table")
    provision = ProvisionTenant(
        DynamoDbTenantDirectory(boto3.client("dynamodb", region_name=arguments.region), arguments.table)
    )
    deque(starmap(provision.execute, SYNTHETIC_TENANTS), maxlen=0)


if __name__ == "__main__":
    main()

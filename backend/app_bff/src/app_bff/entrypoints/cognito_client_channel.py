import os
from functools import lru_cache

import boto3


@lru_cache(maxsize=32)
def confidential_client_name(pool_id: str, client_id: str) -> str:
    client = boto3.client("cognito-idp", region_name=os.environ["AWS_REGION"])
    description = client.describe_user_pool_client(UserPoolId=pool_id, ClientId=client_id)["UserPoolClient"]
    return description["ClientName"] if description.get("ClientSecret") else ""

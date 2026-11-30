from mypy_boto3_ssm.client import SSMClient

from app_bff.adapters.key_ring import KeyRing


def load_key_ring(client: SSMClient, parameter_name: str) -> KeyRing:
    parameter = client.get_parameter(Name=parameter_name, WithDecryption=True)
    return KeyRing.from_json(parameter["Parameter"]["Value"])

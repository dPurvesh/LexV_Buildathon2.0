import json
import os
import urllib.request
import boto3

sns = boto3.client("sns")
RPC_URL = os.environ.get("RPC_URL", "https://mariorpc.mstblockchain.com/")
RELAYER = os.environ.get("RELAYER_ADDRESS", "")
TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", "")


def rpc_call(method, params):
    payload = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": 1}).encode()
    req = urllib.request.Request(RPC_URL, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode())["result"]


def lambda_handler(event, context):
    chain_id = int(rpc_call("eth_chainId", []), 16)
    latest_block = int(rpc_call("eth_blockNumber", []), 16)
    balance_mstc = None

    if RELAYER:
        wei = int(rpc_call("eth_getBalance", [RELAYER, "latest"]), 16)
        balance_mstc = round(wei / 1e18, 4)
        if balance_mstc < 0.5 and TOPIC_ARN:
            sns.publish(
                TopicArn=TOPIC_ARN,
                Subject="[LEXVAULT] Low MST Mainnet Relayer Gas Warning",
                Message=f"Relayer {RELAYER} balance is {balance_mstc} MSTC at block #{latest_block}.",
            )

    status = {
        "network": "MST Mainnet",
        "chain_id": chain_id,
        "latest_block": latest_block,
        "relayer_balance_mstc": balance_mstc,
    }
    print(json.dumps(status))
    return {"statusCode": 200, "body": json.dumps(status)}

import json
from web3 import Web3

Ethereum_Endpoint = 'https://blockchain-bsides-secret.challenges.bsides.shellmates.club/e667cab3-ae5b-4dae-9e9d-98c95cb21738?token=leoaInosbv_kMvKVR7W0QuTxmUFJD5UoGtIVfFA9q7k'
w3 = Web3(Web3.HTTPProvider(Ethereum_Endpoint))

Setup_json_file_path = "./abi_dist/Setup.abi"
BSidesSecret_json_file_path = "./abi_dist/BSidesSecret.abi"

def get_json_file_as_dict(file_path):
    with open(file_path, "r") as f:
        return json.load(f)

Setup_contract_address = '0x7bcc62155e4590911Dd4d1D853e52DCB3cEd0bBc'

Setup_contract_json = get_json_file_as_dict(Setup_json_file_path)

Setup_contract = w3.eth.contract(
    address=Setup_contract_address,
    abi=Setup_contract_json
)

BSidesSecret_contract_address = Setup_contract.functions.TARGET().call()

BSidesSecret_contract_json = get_json_file_as_dict(
    BSidesSecret_json_file_path
)

BSidesSecret_contract = w3.eth.contract(
    address=BSidesSecret_contract_address,
    abi=BSidesSecret_contract_json
)

# Wallet
private_key = "fa838b9932a93a3b9c6c5e5fdca03759cd28615a35c156fff57be106cd5376b7"

account = w3.eth.account.from_key(private_key)
sender_address = account.address
data = "0x000000000000000000000000000000000000000000000000000000000000ec9c"

nonce = w3.eth.get_transaction_count(sender_address)

tx = BSidesSecret_contract.functions.talk(data).build_transaction({
    'from': sender_address,
    'nonce': nonce,
    'chainId': w3.eth.chain_id,
    'gas': 200000,
    'gasPrice': w3.eth.gas_price
})

signed_tx = account.sign_transaction(tx)
tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)

receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

print("Status:", receipt.status)

if (Setup_contract.functions.isSolved().call()):
    print("Complete!")
else:
    print("Oops!")


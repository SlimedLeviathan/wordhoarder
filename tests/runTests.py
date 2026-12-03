# use this file to run all tests

import requests

# check for if the server is running
assert requests.get("http://localhost:8000/").status_code == 200

# run each component test
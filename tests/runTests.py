# use this file to run all tests
import requests

# check for if the server is running
try:
    assert requests.get("http://localhost:8000/").status_code == 200
except:
    print("The server is not running, please start it in a new terminal, then try running the tests again.")

# run each component test
from component.authSequenceTest import authTest
from component.component_test_for_scorer import scoreTest

authTests = authTest()

print(str(authTests[0]) + " of " + str(authTests[1]) + " Auth Tests passed.\n")

scoreTests = scoreTest()

print(str(scoreTests[0]) + " of " + str(scoreTests[1]) + " Score Tests passed.\n")
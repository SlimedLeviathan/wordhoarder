import requests

def authTest(verbose=False):
    print("Running Auth Tests...")

    # helper print to stop verboseness
    def Print(text:str):
        if verbose:
            print(text)
        
    # All of the things that need to be tested with the auth sequence is:

    # Create a user
    # Log in (Obtain their tokens + refresh their tokens)
    # Get their information
    # Do an authorized action
    # Delete their user

    url = "http://localhost:8000"

    username = "testUser"
    password = "t3stPass!"

    global totalTests, testsPassed
    
    testsPassed = 0
    totalTests = 0
    
    # helper function to keep track of tests
    def test(conditional:bool):
        global totalTests, testsPassed
        
        totalTests += 1
        
        if conditional:
            testsPassed += 1

    # Create a test user
    r = requests.post(url + "/models/players/", json={
        "username":username,
        "password":password,
        "email":"testUser@example.com"
    })

    # test we got the right status code
    test(r.status_code == 200)
    Print(r.json())

    # now we obtain the tokens (log in) using the players credentials
    r = requests.post(url + "/token/obtain/", {"username":username, "password":password})

    test(r.status_code == 200)
    tokens = r.json()

    # if we didnt get a token, that means that the player does not exist
    test("access" in tokens and "refresh" in tokens)
    Print("Player was logged in successfully.")

    # test token refreshing
    r = requests.post(url + "/token/refresh/", {"refresh":tokens["refresh"]})

    test(r.status_code == 200)

    newToken = r.json()

    test("access" in newToken)
    Print("Tokens refreshed properly.")

    tokens["access"] = newToken["access"]

    # now that we have the token, we can get the player
    r = requests.get(url + "/models/players/", headers={"Authorization":"Bearer " + tokens["access"]})

    test(r.status_code == 200)
    Print("Player data grabbed successfully.")

    firstUser = r.json()[0]

    # now we can do an authorized action
    r = requests.post(url + "/main/auth_test/", headers={"Authorization": "Bearer " + tokens["access"]})
    test(r.status_code == 200)
    Print(r.json())

    # Delete both so that we can run these tests multiple times
    r = requests.delete(url + "/models/players/" + str(firstUser["id"]) + "/", headers={"Authorization": "Bearer " + tokens["access"]})

    test(r.status_code == 200)
    Print(r.json())

    # check they are both deleted, by trying to log in
    r = requests.post(url + "/token/obtain/", {"username":username, "password":password})
    test(r.status_code == 401)
    Print(r.json())

    print("Auth Sequence Tests Complete")

    return [testsPassed, totalTests]

# if this file is ran instead of as a group, auto do verbose
if __name__ == "__main__":
    tests = authTest(verbose=True)

    print(str(tests[0]) + " of " + str(tests[1]) + " tests passed.")
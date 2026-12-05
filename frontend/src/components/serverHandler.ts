// this file just contains a lot of functions that streamline the use of getting information from the backend

const accessKey = "userAccessToken"
const refreshKey = "userRefreshToken"

export function isLoggedIn(){
    return localStorage.getItem(accessKey) != null;
}

export function login(username:string, password:string, prefix:string="/api"):Promise<any> {
    // whenever we login, we send the server the users username and password, then get back a access and refresh token

    // we should save both, and use the access token to authorize the user
    // refresh token refreshes the access token when it expires

    const request: RequestInfo = new Request(prefix + "/token/obtain/", {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body:JSON.stringify({
            username:username,
            password:password
        })
    })

    return fetch(request).then(res => {
        return res.json().then((body) => {
            // check for if the response was good
            if (res.status == 200){
                // save the access and refresh tokens if good
                localStorage.setItem(accessKey, body["access"])
                localStorage.setItem(refreshKey, body["refresh"])
            }

            body["status"] = res.status;

            return body;
        })
    })
}

function refresh():Promise<boolean> {
    // sometimes the access token needs to be refreshed, so when this is needed, we return a promise with whether the token was refreshed properly
    const request: RequestInfo = new Request("/api/token/refresh/", {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body:JSON.stringify({
            refresh:localStorage.getItem(refreshKey),
        })
    })
    
    return fetch(request).then(res => {
        if (res.status == 200){
            res.json().then(data => {
                localStorage.setItem(accessKey, data["access"])
            })

            return true;
        }

        return false;
    })
}

// the end parameters for this just stop the function from trying to refresh the access token if it has expired
function req(method:string, url:string, data:object|null, end:boolean = false, prefix:string="/api"):Promise<Response>{
    // check if the userAuthToken exists, and if so, add it to the headers
    let headers:HeadersInit = {
        'Content-Type': 'application/json'
    }
    
    if (localStorage.getItem(accessKey) != null){
        headers = {...headers,
            "Authorization": "Bearer " + localStorage.getItem(accessKey)
        }
    }

    let request: RequestInfo;

    if (data != null && data != undefined){
        request = new Request(prefix + url, {
            method:method,
            headers:headers,
            body:JSON.stringify(data)
        })
    }
    else{
        request = new Request(prefix + url, {
            method:method,
            headers:headers,
        })
    }
    
    return fetch(request)
        .then(res => {

            // 401 is "Unauthorized", which means the access token might have expired
            if (res.status == 401){
                if (!end){
                    // attempt refresh
                    return refresh().then(success => {
                        // if refresh is successful, we retry the action, otherwise we just return null
                        if (success) {
                            // reset the new access token
                            return res.json().then((data) => {
                                localStorage.setItem(accessKey, data["access"]);
                             
                                return req(method, url, data, true);
                            })
                        }
                        
                        // otherwise we just return the original response, and remove the token from the localStorage
                        localStorage.removeItem(accessKey);
                        return res;
                    })
                }
            }
    
            return res;
        })
}

// helper functions that abstract away the end parameter and the method
export function get(url:string, prefix:string = "/api"):Promise<Response> {
    return req("GET", url, null, false, prefix);
}

export function post(url:string, data:object = {}, prefix:string = "/api"):Promise<Response> {
    return req("POST", url, data, false, prefix);  
}

// helper function to sign out easily
export function signOut(){
    localStorage.removeItem(accessKey)
    localStorage.removeItem(refreshKey)
}
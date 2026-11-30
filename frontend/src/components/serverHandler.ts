// this file just contains a lot of functions that streamline the use of getting information from the backend

export function login(username:string, password:string):Promise<JSON> {
    // whenever we login, we send the server the users username and password, then get back a access and refresh token

    // we should save both, and use the access token to authorize the user
    // refresh token refreshes the access token when it expires

    const request: RequestInfo = new Request("/api/token/obtain/", {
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
                localStorage.setItem("userAccessToken", body["access"])
                localStorage.setItem("userRefreshToken", body["refresh"])
            }

            body["status"] = res.status
        
            return body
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
            refresh:localStorage.getItem("userRefreshToken"),
        })
    })
    
    return fetch(request).then(res => {
        if (res.status == 200){
            res.json().then(data => {
                localStorage.setItem("userAccessToken", data["access"])
            })

            return true;
        }

        return false;
    })
}

function req(method:string, url:string, data:object, end:boolean = false):Promise<JSON>{
    
    const request: RequestInfo = new Request("/api" + url, {
        method: method,
        headers:{
            "Authorization": "Bearer " + localStorage.getItem("userAccessToken")
        },
        body:JSON.stringify(data)
    })
    
    return fetch(request)
        .then(res => {
            // 401 is "Unauthorized", which means the access token might have expired
            if (res.status == 401){
                if (end){
                    // attempt refresh
                    return refresh().then(success => {
                        // if refresh is successful, we retry the action, otherwise we just return null
                        if (success) {
                            return req(method, url, data, true);
                        }
    
                        return null;
                    })
                }
                
                // this would happen if end is true (so if the access token was expired 2 times or the endpoint came back as 401 2 times.)
                return null;
            }
    
            return res.json();
        })
}

// the end functions for these just stop the function from trying to refresh the access token if it has expired
export function get(url:string, data:object):Promise<JSON> {
    return req("GET", url, data);
}

export function post(url:string, data:object):Promise<JSON> {
    return req("POST", url, data);  
}
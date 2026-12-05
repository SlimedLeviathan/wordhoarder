import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import LandingView from '../../views/LandingView.vue'
import SignUpView from '../../views/SignUpView.vue'
import LoginView from '../../views/LoginView.vue'
import GameView from '../../views/GameView.vue'
import * as serverHandler from '../../components/serverHandler.ts'

const apiUrl = "http://localhost:8000"

// delete user if they exist
let res = await fetch(new Request(apiUrl + "/token/obtain/", {
    method:"POST",
    "headers":{
        'Content-Type': 'application/json'
    },
    body:JSON.stringify({
        "username":"testUser",
        "password":"testUser!2"
    })
}))

if (res.status == 200){
    await res.json().then((body) => {
        return fetch(new Request(apiUrl + "/models/players/", {
            method:"GET",
            "headers":{
                "Authorization":"Bearer " + body["access"]
            }
        })).then((res) => {
            return res.json().then((userData) => {
                return fetch(new Request(apiUrl + "/models/players/" + userData[0]["id"] + "/", {
                    method:"DELETE",
                    "headers":{
                        "Authorization":"Bearer " + body["access"]
                    },
                }))
            })
        })
    })
}

// setup a mock for the router
const pushMock = vi.fn()
vi.mock('vue-router', () => ({
  useRouter: () => ({
    push: pushMock,
  }),
}))

// dont set up a mock for the server handler here, since we are actually calling the server now to make sure both sides work correctly
describe('Landing Page', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.spyOn(window, 'alert').mockImplementation(() => {})
    vi.useRealTimers()
  })

  it('Landing View to Register View', async () => {
    const wrapper = mount(LandingView)

    await flushPromises()

    const registerButton = wrapper.find('button#signupBtn')

    // Click register button
    await registerButton.trigger('click')
    await flushPromises()

    // expects the signup page button to have been pushed, and the page to change to the sign up page
    expect(pushMock).toHaveBeenCalled()
    expect(pushMock).toHaveBeenCalledWith("/signup")
})

it("Register User", async () => {
    const ogPost = serverHandler.post

    const postSpy = vi.spyOn(serverHandler, "post").mockImplementation((url:string, data) => {
        return ogPost(url, data, "http://localhost:8000")
    })

    const alertSpy = vi.spyOn(window, "alert")

    const wrapper = mount(SignUpView)

    // put in user information
    wrapper.find("#username").setValue("testUser")
    wrapper.find("#email").setValue("test@example.com")
    wrapper.find("#password").setValue("testUser!2")
    wrapper.find("#confirmPassword").setValue("testUser!2")
    
    // press register button to complete registration
    const registerButton = wrapper.find('form')
    
    // Click register button
    await registerButton.trigger('submit.prevent')

    // check that the registration was completed by going to the login page, as well as checking the alert
    await postSpy.mock.results[0]?.value

    expect(alertSpy).toHaveBeenCalled()
    
    expect(pushMock).toHaveBeenCalled()
    expect(pushMock).toHaveBeenCalledWith("/login")
}, 20_000)

it("Log in", async () => {
    const ogLogin = serverHandler.login

    const loginSpy = vi.spyOn(serverHandler, "login").mockImplementation((user, pass) => {
        return ogLogin(user, pass, "http://localhost:8000")
    })

    const wrapper = mount(LoginView)
    
    // put information into the correct fields
    wrapper.find("#email").setValue("testUser")
    wrapper.find("#password").setValue("testUser!2")

    // press login button
    await wrapper.find(".login-form").trigger("submit.prevent")

    // login should be successful by going to the game screen
    await loginSpy.mock.results[0]?.value
    
    expect(pushMock).toHaveBeenCalled()
    expect(pushMock).toHaveBeenCalledWith("/game")
  })

  it("Play Game", async () => {
    const ogPost = serverHandler.post

    const postSpy = vi.spyOn(serverHandler, "post").mockImplementation((url:string, data) => {
        return ogPost(url, data, "http://localhost:8000")
    })

    const ogGet = serverHandler.get

    const getSpy = vi.spyOn(serverHandler, "get").mockImplementation((url:string) => {
        return ogGet(url, "http://localhost:8000")
    })

    // get user id
    let userId = await fetch(new Request(apiUrl + "/models/players/", {
            method:"GET",
            "headers":{
                "Authorization":"Bearer " + localStorage.getItem("userAccessToken")
            }
        })).then((res) => {
            return res.json().then((body) => {
                return body[0]["id"]
            })
        })

    const wrapper = mount(GameView, {
        global: {
        stubs: {
            TutorialModal: true,
        },
        },
    })

    const input = wrapper.find('input.word-input')
    const submitButton = wrapper.find('button.btn-send')

    await input.setValue('good')
    await submitButton.trigger('click')

    await postSpy.mock.results[0]?.value

    expect(postSpy).toHaveBeenCalledWith("/models/players/" + userId + "/addWord/")
  })
})
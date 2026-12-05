import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import GameView from '../../views/GameView.vue'
import { get, post } from '@/components/serverHandler.ts'

// 1. 模擬 vue-router 的 useRouter
const pushMock = vi.fn()
vi.mock('vue-router', () => ({
  useRouter: () => ({
    push: pushMock,
  }),
}))

// 2. 模擬 serverHandler 的 get 與 post，避免測試時真的發送網路請求
vi.mock('@/components/serverHandler.ts', () => ({
  get: vi.fn(),
  post: vi.fn(),
}))

describe('GameView Submit button', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.spyOn(window, 'alert').mockImplementation(() => {})

    // 讓元件掛載時的兩個 get() 都有安全的預設回應
    vi.mocked(get).mockImplementation((url: string) => {
      if (url === '/models/players/') {
        return Promise.resolve({
          status: 200,
          json: async () => [{ id: 1, currentList: [] }],
        }) as any
      }
      if (url === '/models/dayData/currentDay/') {
        return Promise.resolve({
          status: 200,
          json: async () => ({ phrase: 'Have a good day' }),
        }) as any
      }
      return Promise.resolve({
        status: 200,
        json: async () => ({}),
      }) as any
    })
  })

  it('adds valid word, clears input, and updates client-side list when clicking Submit', async () => {
    vi.mocked(post).mockResolvedValue({
      status: 200,
      json: async () => ({ score: 30 }),
    } as any)

    const wrapper = mount(GameView, {
      global: {
        // 避免子元件 TutorialModal 干擾測試
        stubs: {
          TutorialModal: true,
        },
      },
    })

    await flushPromises()

    const input = wrapper.find('input.word-input')
    const submitButton = wrapper.find('button.btn-send')

    // 模擬輸入單字並點擊 Submit
    await input.setValue('dog')
    await submitButton.trigger('click')
    await flushPromises()

    // 驗證 client-side 結果：輸入框清空、單字轉大寫加入歷史清單、計數更新
    expect((input.element as HTMLInputElement).value).toBe('')
    expect(wrapper.text()).toContain('Guessed Words (1)')
    expect(wrapper.find('.history-list').text()).toContain('DOG')
    expect(wrapper.find('.history-list').text()).toContain('+30')
  })

  it('blocks invalid word not in today phrase when clicking Submit', async () => {
    const wrapper = mount(GameView, {
      global: {
        stubs: {
          TutorialModal: true,
        },
      },
    })

    await flushPromises()

    const input = wrapper.find('input.word-input')
    const submitButton = wrapper.find('button.btn-send')

    // 'Z' 不在 "Have a good day" 字母池中
    await input.setValue('zoo')
    await submitButton.trigger('click')

    expect(window.alert).toHaveBeenCalledWith(
      "Invalid! You can only use letters from today's phrase."
    )
    expect(wrapper.text()).toContain('Guessed Words (0)')
  })

  it('blocks duplicate word when clicking Submit again', async () => {
    vi.mocked(post).mockResolvedValue({
      status: 200,
      json: async () => ({ score: 40 }),
    } as any)

    const wrapper = mount(GameView, {
      global: {
        stubs: {
          TutorialModal: true,
        },
      },
    })

    await flushPromises()

    const input = wrapper.find('input.word-input')
    const submitButton = wrapper.find('button.btn-send')

    await input.setValue('good')
    await submitButton.trigger('click')
    await flushPromises()

    // 再次提交相同單字
    await input.setValue('good')
    await submitButton.trigger('click')

    expect(window.alert).toHaveBeenCalledWith('You already found this word!')
    expect(wrapper.text()).toContain('Guessed Words (1)')
  })
})
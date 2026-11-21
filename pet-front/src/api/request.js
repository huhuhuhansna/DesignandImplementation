import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '../router'

// 开发时直连后端，打包后走同源（留空），由后端或 nginx 转发
export const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://127.0.0.1:8000'

const request = axios.create({
  baseURL: API_BASE,
  timeout: 150000 // AI 接口慢，超时给长一点
})

// 请求前带上 token
request.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = 'Bearer ' + token
  }
  return config
})

// 统一处理报错，401 直接踢回登录页
request.interceptors.response.use(
  res => res.data,
  err => {
    const detail = err.response?.data?.detail
    if (!axios.isCancel(err)) {
      const msg = typeof detail === 'string'
        ? detail
        : (Array.isArray(detail) ? '填写内容有误，请检查后再试' : '请求失败，请稍后再试')
      if (!err.config?.silentError) ElMessage.error(msg)
    }
    if (err.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      router.push('/login')
    }
    return Promise.reject(err)
  }
)

export default request

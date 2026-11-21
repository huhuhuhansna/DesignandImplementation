import request, { API_BASE } from './request'

export { API_BASE }

// 认证
export const login = data => request.post('/api/auth/login', data)
export const register = data => request.post('/api/auth/register', data)
export const getDoctors = () => request.get('/api/auth/doctors')
export const getMe = () => request.get('/api/auth/me')
export const updateProfile = data => request.put('/api/auth/me', data)
export const changePassword = data => request.put('/api/auth/password', data)

// 用户管理（管理员）
export const getUsers = params => request.get('/api/auth/users', { params })
export const createUser = data => request.post('/api/auth/users', data)
export const updateUser = (id, data) => request.put(`/api/auth/users/${id}`, data)
export const deleteUser = id => request.delete(`/api/auth/users/${id}`)

// 宠物
export const getPets = () => request.get('/api/pet')
export const getPet = id => request.get(`/api/pet/${id}`)
export const addPet = data => request.post('/api/pet', data)
export const updatePet = (id, data) => request.put(`/api/pet/${id}`, data)
export const deletePet = id => request.delete(`/api/pet/${id}`)
export const uploadPhoto = (id, file) => {
  const fd = new FormData()
  fd.append('file', file)
  return request.post(`/api/pet/${id}/photo`, fd, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

// 疫苗
export const getVaccines = petId => request.get(`/api/vaccine/pet/${petId}`)
export const addVaccine = data => request.post('/api/vaccine', data)
export const updateVaccine = (id, data) => request.put(`/api/vaccine/${id}`, data)
export const deleteVaccine = id => request.delete(`/api/vaccine/${id}`)

// 成长与诊后管理
export const getCarePets = () => request.get('/api/care/pets')
export const getCareOverview = id => request.get(`/api/care/${id}`)
export const addWeightRecord = (id, data) => request.post(`/api/care/${id}/weights`, data)
export const createCareTask = (id, data) => request.post(`/api/care/${id}/tasks`, data)
export const checkInCareTask = (id, data) => request.post(`/api/care/tasks/${id}/checkin`, data)
export const reviewCareTask = (id, data) => request.post(`/api/care/tasks/${id}/review`, data)

// 病历
export const getMedicals = petId => request.get(`/api/medical/pet/${petId}`)
export const addMedical = data => request.post('/api/medical', data)
export const updateMedical = (id, data) => request.put(`/api/medical/${id}`, data)
export const deleteMedical = id => request.delete(`/api/medical/${id}`)

// 提醒
export const getReminders = params => request.get('/api/reminder', { params })
export const getReminderPets = () => request.get('/api/reminder/my-pets')
export const getTodayCount = () => request.get('/api/reminder/today')
export const addReminder = data => request.post('/api/reminder', data)
export const readReminder = id => request.put(`/api/reminder/${id}/read`)
export const readAll = () => request.put('/api/reminder/read-all')
export const deleteReminder = id => request.delete(`/api/reminder/${id}`)

// AI
export const aiSummary = data => request.post('/api/ai/summary', data)
export const aiAsk = data => request.post('/api/ai/ask', data)
export const aiVaccineAdvice = data => request.post('/api/ai/vaccine-advice', data)

// 统计
export const getOverview = () => request.get('/api/dashboard/overview')
export const getTrend = () => request.get('/api/dashboard/medical-trend')
export const getVaccineType = () => request.get('/api/dashboard/vaccine-type')
export const getPetSpecies = () => request.get('/api/dashboard/pet-species')

// 公告
export const getNotices = () => request.get('/api/notice')
export const addNotice = data => request.post('/api/notice', data)
export const updateNotice = (id, data) => request.put(`/api/notice/${id}`, data)
export const deleteNotice = id => request.delete(`/api/notice/${id}`)

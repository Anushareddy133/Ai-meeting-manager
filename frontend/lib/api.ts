import axios, { AxiosError, AxiosResponse } from 'axios'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api'

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000, // 30 second timeout
})

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor to handle auth errors and common errors
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    
    // Handle common error cases
    if (error.code === 'ECONNABORTED') {
      throw new Error('Request timeout. Please try again.')
    }
    
    if (!error.response) {
      throw new Error('Network error. Please check your connection.')
    }
    
    return Promise.reject(error)
  }
)

// API Service Classes for better organization
export class AuthAPI {
  static async login(email: string, password: string) {
    const response = await api.post('/auth/login', { email, password })
    return response.data
  }

  static async register(userData: any) {
    const response = await api.post('/auth/register', userData)
    return response.data
  }

  static async getProfile() {
    const response = await api.get('/auth/me')
    return response.data
  }

  static async updateProfile(data: any) {
    const response = await api.put('/auth/profile', data)
    return response.data
  }
}

export class MeetingsAPI {
  static async getMeetings(params?: any) {
    const response = await api.get('/meetings/', { params })
    return response.data
  }

  static async getMeeting(id: string) {
    const response = await api.get(`/meetings/${id}`)
    return response.data
  }

  static async createMeeting(data: any) {
    const response = await api.post('/meetings/', data)
    return response.data
  }

  static async updateMeeting(id: string, data: any) {
    const response = await api.put(`/meetings/${id}`, data)
    return response.data
  }

  static async deleteMeeting(id: string) {
    const response = await api.delete(`/meetings/${id}`)
    return response.data
  }

  static async addParticipant(meetingId: string, data: any) {
    const response = await api.post(`/meetings/${meetingId}/participants`, data)
    return response.data
  }

  static async updateParticipant(meetingId: string, participantId: string, data: any) {
    const response = await api.put(`/meetings/${meetingId}/participants/${participantId}`, data)
    return response.data
  }

  static async deleteParticipant(meetingId: string, participantId: string) {
    const response = await api.delete(`/meetings/${meetingId}/participants/${participantId}`)
    return response.data
  }
}

export class AIAPI {
  static async transcribe(meetingId: string) {
    const response = await api.post(`/ai/transcribe/${meetingId}`)
    return response.data
  }

  static async summarize(meetingId: string) {
    const response = await api.post(`/ai/summarize/${meetingId}`)
    return response.data
  }

  static async extractActionItems(meetingId: string) {
    const response = await api.post(`/ai/action-items/${meetingId}`)
    return response.data
  }

  static async chatAboutMeeting(
    meetingId: string,
    message: string,
    conversationHistory: Array<{ role: string; content: string }> = []
  ) {
    const response = await api.post(`/ai/meeting-chat/${meetingId}`, {
      message,
      conversation_history: conversationHistory
    })
    return response.data
  }
}

export class FileUploadAPI {
  static async uploadFile(file: File, meetingId: string, fileType: 'audio' | 'video' | 'document') {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('file_type', fileType)

    const response = await api.post(`/files/upload/${meetingId}`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
    return response.data
  }

  static async getUploadProgress(uploadId: string) {
    const response = await api.get(`/file-upload/progress/${uploadId}`)
    return response.data
  }
}

export class TagsAPI {
  static async getTags(params?: any) {
    const response = await api.get('/tags', { params })
    return response.data
  }

  static async createManualTag(meetingId: string, tagName: string, score: number = 1.0) {
    const response = await api.post(`/tags/${meetingId}`, {
      tag_name: tagName,
      score,
    })
    return response.data
  }

  static async deleteTag(tagId: string) {
    const response = await api.delete(`/tags/${tagId}`)
    return response.data
  }
}

export class ReportsAPI {
  static async getReports(params?: any) {
    const response = await api.get('/reports/', { params })
    return response.data
  }

  static async generateReport(type: string, params?: any) {
    const format = params?.format || 'json'
    const response = await api.post('/reports/generate', { 
      report_type: type,
      filters: params,
      format: format
    }, {
      responseType: format === 'json' ? 'json' : 'blob'
    })
    
    // If it's a file download (CSV or PDF), trigger download
    if (format === 'csv' || format === 'pdf') {
      const blob = new Blob([response.data], { 
        type: format === 'csv' ? 'text/csv' : 'application/pdf' 
      })
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `report_${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.${format}`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
      
      return { success: true, message: 'Report downloaded successfully' }
    }
    
    return response.data
  }

  static async exportReport(reportId: string, format: 'pdf' | 'csv' | 'excel') {
    const response = await api.get(`/reports/${reportId}/export`, {
      params: { format },
      responseType: 'blob'
    })
    return response.data
  }
}

export class BillingAPI {
  static async getBillingInfo() {
    const response = await api.get('/billing/')
    return response.data
  }

  static async getInvoices(params?: any) {
    const response = await api.get('/billing/invoices', { params })
    return response.data
  }

  static async getUsageStats() {
    const response = await api.get('/billing/usage')
    return response.data
  }

  static async createPaymentIntent(invoiceId: string) {
    const response = await api.post(`/billing/payment/create-intent/${invoiceId}`)
    return response.data
  }

  static async createCheckoutSession(invoiceId: string) {
    const response = await api.post(`/billing/payment/checkout/${invoiceId}`)
    return response.data
  }

  static async getInvoiceDetails(invoiceId: string) {
    const response = await api.get(`/billing/invoices/${invoiceId}`)
    return response.data
  }
}

export class AdminAPI {
  static async getSystemStats() {
    const response = await api.get('/admin/stats')
    return response.data
  }

  static async getUsers(params?: any) {
    const response = await api.get('/admin/users', { params })
    return response.data
  }

  static async getAuditLogs(params?: any) {
    const response = await api.get('/admin/audit-logs', { params })
    return response.data
  }

  static async activateUser(userId: string) {
    const response = await api.put(`/admin/users/${userId}/activate`)
    return response.data
  }

  static async deactivateUser(userId: string) {
    const response = await api.put(`/admin/users/${userId}/deactivate`)
    return response.data
  }

  static async getClients(params?: any) {
    const response = await api.get('/admin/clients', { params })
    return response.data
  }

  static async createClient(data: any) {
    const response = await api.post('/admin/clients', data)
    return response.data
  }

  static async updateClient(id: string, data: any) {
    const response = await api.put(`/admin/clients/${id}`, data)
    return response.data
  }
}

export class CalendarAPI {
  static async getZoomStatus() {
    const response = await api.get('/calendar/zoom/status')
    return response.data
  }

  static async connectZoom() {
    const response = await api.get('/calendar/zoom/connect')
    return response.data
  }

  static async syncMeetingRecordings(meetingId: string) {
    const response = await api.post(`/calendar/zoom/sync-recordings/${meetingId}`)
    return response.data
  }

  static async syncAllRecordings(fromDate?: string, toDate?: string) {
    const response = await api.post('/calendar/zoom/sync-all-recordings', null, {
      params: { from_date: fromDate, to_date: toDate }
    })
    return response.data
  }
}

export default api

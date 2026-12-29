'use client'

import React, { createContext, useContext, useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { AuthAPI } from '@/lib/api'

interface User {
  id: string
  name: string
  email: string
  role: 'customer' | 'organizer' | 'admin'
  client_id?: string
  created_at: string
  updated_at: string
}

interface AuthContextType {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (userData: RegisterData) => Promise<void>
  logout: () => void
  refreshUser: () => Promise<void>
  forceRefresh: () => Promise<void>
}

interface RegisterData {
  name: string
  email: string
  password: string
  role: 'customer' | 'organizer'
  client_id?: string
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const router = useRouter()

  useEffect(() => {
    checkAuth()
  }, [])

  const checkAuth = async () => {
    try {
      const token = localStorage.getItem('token')
      if (!token) {
        setLoading(false)
        return
      }

      const response = await AuthAPI.getProfile()
      setUser(response.user)
      
      // If user doesn't have client_id, try to refresh once more
      if (response.user && !response.user.client_id) {
        console.log('User missing client_id, attempting refresh...')
        // Wait a moment and try again
        setTimeout(async () => {
          try {
            const refreshResponse = await AuthAPI.getProfile()
            if (refreshResponse.user && refreshResponse.user.client_id) {
              setUser(refreshResponse.user)
              console.log('User client_id updated after refresh')
            }
          } catch (error) {
            console.error('Failed to refresh user client_id:', error)
          }
        }, 1000)
      }
    } catch (error) {
      console.error('Auth check failed:', error)
      localStorage.removeItem('token')
    } finally {
      setLoading(false)
    }
  }

  const login = async (email: string, password: string) => {
    try {
      const response = await AuthAPI.login(email, password)
      const { token, user } = response
      
      localStorage.setItem('token', token)
      setUser(user)
      router.push('/dashboard')
    } catch (error: any) {
      throw new Error(error.response?.data?.error || 'Login failed')
    }
  }

  const register = async (userData: RegisterData) => {
    try {
      const response = await AuthAPI.register(userData)
      const { token, user } = response
      
      localStorage.setItem('token', token)
      setUser(user)
      router.push('/dashboard')
    } catch (error: any) {
      throw new Error(error.response?.data?.error || 'Registration failed')
    }
  }

  const logout = () => {
    localStorage.removeItem('token')
    setUser(null)
    router.push('/')
  }

  const refreshUser = async () => {
    try {
      const token = localStorage.getItem('token')
      if (!token) {
        setUser(null)
        return
      }

      const response = await AuthAPI.getProfile()
      setUser(response.user)
    } catch (error) {
      console.error('Auth refresh failed:', error)
      localStorage.removeItem('token')
      setUser(null)
    }
  }

  const forceRefresh = async () => {
    setLoading(true)
    try {
      await refreshUser()
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser, forceRefresh }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

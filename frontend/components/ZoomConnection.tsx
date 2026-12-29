'use client'

import { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Video, CheckCircle, XCircle, Loader2, ExternalLink } from 'lucide-react'
import { CalendarAPI } from '@/lib/api'
import toast from 'react-hot-toast'

interface ZoomConnectionStatus {
  connected: boolean
  expires_at?: string
  expired?: boolean
}

interface ZoomConnectionProps {
  userRole: string
}

export default function ZoomConnection({ userRole }: ZoomConnectionProps) {
  const [status, setStatus] = useState<ZoomConnectionStatus | null>(null)
  const [loading, setLoading] = useState(true)
  const [connecting, setConnecting] = useState(false)

  useEffect(() => {
    if (userRole === 'organizer' || userRole === 'admin') {
      fetchZoomStatus()
      // Refresh status every 30 seconds
      const interval = setInterval(() => {
        fetchZoomStatus()
      }, 30000)
      return () => clearInterval(interval)
    }
  }, [userRole])

  // Refresh status when component becomes visible (e.g., after OAuth callback)
  useEffect(() => {
    const handleFocus = () => {
      if (userRole === 'organizer' || userRole === 'admin') {
        fetchZoomStatus()
      }
    }
    const handleVisibilityChange = () => {
      if (!document.hidden && (userRole === 'organizer' || userRole === 'admin')) {
        fetchZoomStatus()
      }
    }
    window.addEventListener('focus', handleFocus)
    document.addEventListener('visibilitychange', handleVisibilityChange)
    return () => {
      window.removeEventListener('focus', handleFocus)
      document.removeEventListener('visibilitychange', handleVisibilityChange)
    }
  }, [userRole])

  // Check if we're returning from OAuth callback (URL contains zoom callback params)
  useEffect(() => {
    const urlParams = new URLSearchParams(window.location.search)
    if (urlParams.get('code') && urlParams.get('state')) {
      // We're returning from Zoom OAuth, refresh status after a short delay
      setTimeout(() => {
        fetchZoomStatus()
      }, 2000)
    }
  }, [])

  const fetchZoomStatus = async () => {
    try {
      setLoading(true)
      const response = await CalendarAPI.getZoomStatus()
      console.log('Zoom status response:', response) // Debug log
      if (response.success && response.status) {
        setStatus(response.status)
      } else {
        // If no status or not successful, set as not connected
        setStatus({ connected: false })
      }
    } catch (error) {
      console.error('Failed to fetch Zoom status:', error)
      setStatus({ connected: false })
    } finally {
      setLoading(false)
    }
  }

  const handleConnect = async () => {
    try {
      setConnecting(true)
      const response = await CalendarAPI.connectZoom()
      if (response.success && response.auth_url) {
        // Redirect to Zoom OAuth
        window.location.href = response.auth_url
      } else {
        toast.error('Failed to initiate Zoom connection')
      }
    } catch (error) {
      console.error('Failed to connect Zoom:', error)
      toast.error('Failed to connect Zoom account')
    } finally {
      setConnecting(false)
    }
  }

  if (userRole !== 'organizer' && userRole !== 'admin') {
    return null
  }

  if (loading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center">
            <Video className="h-5 w-5 mr-2" />
            Zoom Integration
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center py-4">
            <Loader2 className="h-5 w-5 animate-spin text-gray-400" />
          </div>
        </CardContent>
      </Card>
    )
  }

  const isConnected = status?.connected === true
  let expiresAt: Date | null = null
  // Use backend's expired flag if available, otherwise calculate
  let isExpired = status?.expired === true
  
  if (status?.expires_at) {
    try {
      expiresAt = new Date(status.expires_at)
      // Check if date is valid
      if (isNaN(expiresAt.getTime())) {
        console.warn('Invalid expires_at date:', status.expires_at)
        expiresAt = null
      } else if (status?.expired === undefined) {
        // Only calculate if backend didn't provide expired flag
        isExpired = expiresAt < new Date()
      }
    } catch (e) {
      console.error('Error parsing expires_at:', e, status.expires_at)
      expiresAt = null
    }
  }
  
  // Debug logging (remove in production)
  if (process.env.NODE_ENV === 'development') {
    console.log('Zoom connection status:', { 
      isConnected, 
      expiresAt: expiresAt?.toISOString(), 
      isExpired, 
      backendExpired: status?.expired,
      status,
      currentTime: new Date().toISOString()
    })
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center">
          <Video className="h-5 w-5 mr-2" />
          Zoom Integration
        </CardTitle>
        <CardDescription>
          Connect your Zoom account to automatically sync meetings and recordings
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              {isConnected && !isExpired ? (
                <>
                  <CheckCircle className="h-5 w-5 text-green-500" />
                  <div>
                    <p className="font-medium text-gray-900">Connected</p>
                    {expiresAt && (
                      <p className="text-sm text-gray-500">
                        Expires: {expiresAt.toLocaleDateString()}
                      </p>
                    )}
                  </div>
                </>
              ) : (
                <>
                  <XCircle className="h-5 w-5 text-gray-400" />
                  <div>
                    <p className="font-medium text-gray-900">Not Connected</p>
                    <p className="text-sm text-gray-500">
                      {isExpired ? 'Connection expired' : 'Connect your Zoom account'}
                    </p>
                  </div>
                </>
              )}
            </div>
            <Badge variant={isConnected && !isExpired ? 'default' : 'secondary'}>
              {isConnected && !isExpired ? 'Active' : 'Inactive'}
            </Badge>
          </div>

          {!isConnected || isExpired ? (
            <Button
              onClick={handleConnect}
              disabled={connecting}
              className="w-full"
            >
              {connecting ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Connecting...
                </>
              ) : (
                <>
                  <ExternalLink className="h-4 w-4 mr-2" />
                  Connect Zoom Account
                </>
              )}
            </Button>
          ) : (
            <div className="bg-green-50 border border-green-200 rounded-lg p-3">
              <p className="text-sm text-green-800">
                Your Zoom account is connected. Meetings and recordings will sync automatically.
              </p>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  )
}


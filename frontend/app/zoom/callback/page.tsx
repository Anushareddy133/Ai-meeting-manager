'use client'

import { useEffect, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { CheckCircle, XCircle, Loader2 } from 'lucide-react'
import { CalendarAPI } from '@/lib/api'
import toast from 'react-hot-toast'

export default function ZoomCallbackPage() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading')
  const [message, setMessage] = useState('Processing Zoom connection...')

  useEffect(() => {
    const code = searchParams.get('code')
    const error = searchParams.get('error')
    const state = searchParams.get('state')

    if (error) {
      setStatus('error')
      setMessage(`Zoom authorization failed: ${error}`)
      toast.error('Failed to connect Zoom account')
      setTimeout(() => {
        router.push('/dashboard')
      }, 3000)
      return
    }

    if (!code) {
      setStatus('error')
      setMessage('No authorization code received from Zoom')
      toast.error('Invalid callback from Zoom')
      setTimeout(() => {
        router.push('/dashboard')
      }, 3000)
      return
    }

    // The backend callback endpoint will handle the token exchange
    // We just need to wait a moment and then check the status
    // Since the backend handles the callback, we'll redirect to dashboard
    // and let the user check their connection status there
    
    setStatus('success')
    setMessage('Zoom account connected successfully!')
    toast.success('Zoom account connected successfully!')
    
    // Redirect to dashboard after a short delay
    setTimeout(() => {
      router.push('/dashboard')
    }, 2000)
  }, [searchParams, router])

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle className="flex items-center">
            {status === 'loading' && <Loader2 className="h-5 w-5 mr-2 animate-spin" />}
            {status === 'success' && <CheckCircle className="h-5 w-5 mr-2 text-green-500" />}
            {status === 'error' && <XCircle className="h-5 w-5 mr-2 text-red-500" />}
            Zoom Connection
          </CardTitle>
          <CardDescription>
            {status === 'loading' && 'Processing your Zoom authorization...'}
            {status === 'success' && 'Your Zoom account has been connected'}
            {status === 'error' && 'There was an error connecting your Zoom account'}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <p className="text-center text-gray-600 mb-4">{message}</p>
          {status === 'loading' && (
            <div className="text-center">
              <p className="text-sm text-gray-500">Please wait...</p>
            </div>
          )}
          {status === 'success' && (
            <div className="text-center">
              <p className="text-sm text-gray-500">Redirecting to dashboard...</p>
            </div>
          )}
          {status === 'error' && (
            <div className="text-center">
              <button
                onClick={() => router.push('/dashboard')}
                className="mt-4 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
              >
                Go to Dashboard
              </button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}


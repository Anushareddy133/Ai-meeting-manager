
'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { MeetingsAPI, AuthAPI } from '@/lib/api'
import { useAuth } from '@/lib/auth-context'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Calendar, Clock, Users, Link as LinkIcon, FileText, Video, CheckCircle } from 'lucide-react'
import { CalendarAPI } from '@/lib/api'
import Link from 'next/link'
import toast from 'react-hot-toast'

interface MeetingFormProps {
  meeting?: any
  onSuccess?: () => void
  onCancel?: () => void
}

interface Participant {
  name: string
  email: string
  is_speaker: boolean
  emailError?: string
}

interface RegisteredParticipant {
  id: string
  name: string
  email: string
  role: string
}

export default function MeetingForm({ meeting, onSuccess, onCancel }: MeetingFormProps) {
  const router = useRouter()
  const { user, forceRefresh } = useAuth()

  const [loading, setLoading] = useState(false)
  const [participants, setParticipants] = useState<Participant[]>([])
  const [registeredParticipants, setRegisteredParticipants] = useState<RegisteredParticipant[]>([])
  const [loadingParticipants, setLoadingParticipants] = useState(false)

  const [formData, setFormData] = useState({
    title: meeting?.title || '',
    description: meeting?.description || '',
    start_time: meeting?.start_time ? new Date(meeting.start_time).toISOString().slice(0, 16) : '',
    end_time: meeting?.end_time ? new Date(meeting.end_time).toISOString().slice(0, 16) : '',
    platform_link: meeting?.platform_link || '',
  })

  const [createZoomMeeting, setCreateZoomMeeting] = useState(false)
  const [zoomConnected, setZoomConnected] = useState(false)
  const [checkingZoom, setCheckingZoom] = useState(true)

  // Check Zoom connection status
  useEffect(() => {
    const checkZoomStatus = async () => {
      if (user && (user.role === 'organizer' || user.role === 'admin')) {
        try {
          setCheckingZoom(true)
          const status = await CalendarAPI.getZoomStatus()

          if (status.success && status.status?.connected && !status.status?.expired) {
            setZoomConnected(true)
          }
        } catch (error) {
          console.error('Failed to check Zoom status:', error)
        } finally {
          setCheckingZoom(false)
        }
      } else {
        setCheckingZoom(false)
      }
    }

    checkZoomStatus()
  }, [user])

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target
    setFormData(prev => ({ ...prev, [name]: value }))
  }

  // Load registered users and add a participant row
  const addParticipant = async () => {
    try {
      setLoadingParticipants(true)

      const token = localStorage.getItem('token')

      if (!token) {
        toast.error('Please log in again')
        return
      }

      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api'}/auth/participants`,
        {
          headers: {
            Authorization: `Bearer ${token}`
          }
        }
      )

      if (!response.ok) {
        throw new Error('Failed to fetch registered participants')
      }

      const data = await response.json()

      setRegisteredParticipants(data.participants || [])

      setParticipants(prev => [
        ...prev,
        { name: '', email: '', is_speaker: false }
      ])

    } catch (error) {
      console.error('Participants loading error:', error)
      toast.error('Unable to load registered participants')
    } finally {
      setLoadingParticipants(false)
    }
  }

  const validateEmail = async (email: string): Promise<string | null> => {
    if (!email) return null

    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api'}/meetings/users/search?email=${encodeURIComponent(email)}`,
        {
          headers: {
            Authorization: `Bearer ${localStorage.getItem('token')}`
          }
        }
      )

      if (response.ok) {
        const data = await response.json()
        return data.found ? null : data.message
      }

      return 'Failed to validate email'
    } catch (error) {
      return 'Failed to validate email'
    }
  }

  const updateParticipant = async (
    index: number,
    field: keyof Participant,
    value: string | boolean
  ) => {
    setParticipants(prev => prev.map((p, i) =>
      i === index ? { ...p, [field]: value, emailError: undefined } : p
    ))

    if (field === 'email' && typeof value === 'string') {
      const error = await validateEmail(value)

      if (error) {
        setParticipants(prev => prev.map((p, i) =>
          i === index ? { ...p, emailError: error } : p
        ))
      }
    }
  }

  const removeParticipant = (index: number) => {
    setParticipants(prev => prev.filter((_, i) => i !== index))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!formData.title || !formData.start_time || !formData.end_time) {
      toast.error('Please fill in all required fields')
      return
    }

    if (new Date(formData.start_time) >= new Date(formData.end_time)) {
      toast.error('End time must be after start time')
      return
    }

    const hasEmailErrors = participants.some(p => p.emailError)

    if (hasEmailErrors) {
      toast.error('Please fix email validation errors before submitting')
      return
    }

    const validParticipants = participants.filter(p => p.name.trim() !== '')

    for (const participant of validParticipants) {
      if (participant.email) {
        const error = await validateEmail(participant.email)

        if (error) {
          toast.error(`Invalid email: ${participant.email}. ${error}`)
          return
        }
      }
    }

    try {
      setLoading(true)

      if (!user) {
        toast.error('User not authenticated')
        return
      }

      let currentUser = user

      if (!user.client_id) {
        try {
          await forceRefresh()
          const response = await AuthAPI.getProfile()
          currentUser = response.user

          if (!currentUser.client_id) {
            toast.error('User not associated with a client. Please contact an administrator.')
            return
          }

          toast.success('User data refreshed successfully!')
        } catch (error) {
          console.error('Failed to refresh user data:', error)
          toast.error('User not associated with a client. Please refresh the page and try again.')
          return
        }
      }

      const meetingData = {
        ...formData,
        organizer_id: currentUser.id,
        client_id: currentUser.client_id,
        participants: participants.filter(p => p.name.trim() !== ''),
        start_time: new Date(formData.start_time).toISOString(),
        end_time: new Date(formData.end_time).toISOString(),
        create_zoom_meeting: createZoomMeeting && zoomConnected,
      }

      if (meeting) {
        await MeetingsAPI.updateMeeting(meeting.id, meetingData)
        toast.success('Meeting updated successfully')
      } else {
        const response = await MeetingsAPI.createMeeting(meetingData)

        if (createZoomMeeting && response.meeting?.platform_link) {
          const zoomLink = response.meeting.platform_link

          toast.success(
            (t) => (
              <div className="space-y-2">
                <p className="font-semibold">✅ Meeting created with Zoom!</p>

                <div className="bg-blue-50 p-3 rounded border border-blue-200">
                  <p className="text-xs font-medium text-blue-900 mb-1">Zoom Meeting Link:</p>

                  <div className="flex items-center space-x-2">
                    <a
                      href={zoomLink}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-blue-600 hover:underline text-sm font-medium flex-1 truncate"
                      onClick={() => toast.dismiss(t.id)}
                    >
                      {zoomLink}
                    </a>

                    <button
                      onClick={() => {
                        navigator.clipboard.writeText(zoomLink)
                        toast.success('Zoom link copied to clipboard!', { duration: 2000 })
                      }}
                      className="px-2 py-1 text-xs bg-blue-600 text-white rounded hover:bg-blue-700"
                    >
                      Copy
                    </button>
                  </div>
                </div>

                <p className="text-xs text-gray-600">
                  The link is also saved in the meeting details.
                </p>
              </div>
            ),
            { duration: 15000 }
          )
        } else {
          toast.success('Meeting created successfully')
        }
      }

      onSuccess?.()
      router.push('/dashboard')

    } catch (error: any) {
      console.error('Meeting save error:', error)
      toast.error(error.response?.data?.error || 'Failed to save meeting')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Calendar className="h-5 w-5" />
            {meeting ? 'Edit Meeting' : 'Create New Meeting'}
          </CardTitle>

          <CardDescription>
            {meeting ? 'Update meeting details' : 'Schedule a new meeting with AI-powered features'}
          </CardDescription>
        </CardHeader>

        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">

            {/* Basic Information */}
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Meeting Title *
                </label>

                <Input
                  name="title"
                  value={formData.title}
                  onChange={handleInputChange}
                  placeholder="Enter meeting title"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Description
                </label>

                <textarea
                  name="description"
                  value={formData.description}
                  onChange={handleInputChange}
                  placeholder="Enter meeting description"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  rows={3}
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Start Time *
                  </label>

                  <Input
                    name="start_time"
                    type="datetime-local"
                    value={formData.start_time}
                    onChange={handleInputChange}
                    required
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    End Time *
                  </label>

                  <Input
                    name="end_time"
                    type="datetime-local"
                    value={formData.end_time}
                    onChange={handleInputChange}
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Platform Link
                </label>

                <div className="space-y-3">
                  {!meeting && (user?.role === 'organizer' || user?.role === 'admin') && (
                    <div className="flex items-start space-x-3 p-3 border rounded-lg bg-blue-50">
                      <input
                        type="checkbox"
                        id="create-zoom-meeting"
                        checked={createZoomMeeting}
                        onChange={(e) => setCreateZoomMeeting(e.target.checked)}
                        disabled={!zoomConnected || checkingZoom}
                        className="mt-1"
                      />

                      <div className="flex-1">
                        <label
                          htmlFor="create-zoom-meeting"
                          className="flex items-center cursor-pointer"
                        >
                          <Video className="h-4 w-4 mr-2 text-blue-600" />

                          <span className="font-medium text-gray-900">
                            Create Zoom Meeting
                          </span>

                          {zoomConnected && (
                            <CheckCircle className="h-4 w-4 ml-2 text-green-500" />
                          )}
                        </label>

                        <p className="text-sm text-gray-600 mt-1">
                          {checkingZoom ? (
                            'Checking Zoom connection...'
                          ) : zoomConnected ? (
                            'A Zoom meeting will be created and the join link will be automatically added. Recordings will be automatically downloaded and processed after the meeting ends.'
                          ) : (
                            <span>
                              <Link href="/dashboard" className="text-blue-600 hover:underline">
                                Connect your Zoom account
                              </Link>
                              {' '}to enable automatic meeting creation and recording sync.
                            </span>
                          )}
                        </p>
                      </div>
                    </div>
                  )}

                  <Input
                    name="platform_link"
                    value={formData.platform_link}
                    onChange={handleInputChange}
                    placeholder={createZoomMeeting ? "Will be auto-filled with Zoom link" : "Zoom, Teams, Google Meet, etc."}
                    disabled={createZoomMeeting}
                    className={createZoomMeeting ? "bg-gray-100" : ""}
                  />

                  {createZoomMeeting && (
                    <p className="text-xs text-gray-500">
                      The Zoom meeting link will be automatically generated and added here.
                    </p>
                  )}
                </div>
              </div>
            </div>

            {/* Participants */}
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-lg font-medium text-gray-900">
                  Participants
                </h3>

                <Button
                  type="button"
                  onClick={addParticipant}
                  disabled={loadingParticipants}
                  variant="outline"
                  size="sm"
                >
                  <Users className="h-4 w-4 mr-2" />
                  {loadingParticipants ? 'Loading...' : 'Add Participant'}
                </Button>
              </div>

              {participants.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  <Users className="h-12 w-12 mx-auto mb-4 text-gray-300" />
                  <p>No participants added yet</p>
                  <p className="text-sm">Click "Add Participant" to get started</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {participants.map((participant, index) => (
                    <div
                      key={index}
                      className="flex items-center gap-3 p-3 border rounded-lg"
                    >
                      <div className="flex-1 grid grid-cols-1 md:grid-cols-3 gap-3">
                        <div>
                          <select
                            value={participant.email}
                            onChange={(e) => {
                              const selected = registeredParticipants.find(
                                p => p.email === e.target.value
                              )

                              setParticipants(prev =>
                                prev.map((p, i) =>
                                  i === index
                                    ? {
                                        ...p,
                                        name: selected?.name || '',
                                        email: selected?.email || '',
                                        emailError: undefined
                                      }
                                    : p
                                )
                              )
                            }}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md"
                          >
                            <option value="">Select participant</option>

                            {registeredParticipants.map(user => (
                              <option key={user.id} value={user.email}>
                                {user.name} ({user.role})
                              </option>
                            ))}
                          </select>
                        </div>

                        <div>
                          <Input
                            placeholder="Name"
                            value={participant.name}
                            readOnly
                          />
                        </div>

                        <div>
                          <Input
                            placeholder="Email"
                            value={participant.email}
                            readOnly
                          />
                        </div>
                      </div>

                      <div className="flex items-center gap-2">
                        <label className="flex items-center gap-2 text-sm">
                          <input
                            type="checkbox"
                            checked={participant.is_speaker}
                            onChange={(e) => updateParticipant(index, 'is_speaker', e.target.checked)}
                            className="rounded"
                          />
                          Speaker
                        </label>

                        <Button
                          type="button"
                          onClick={() => removeParticipant(index)}
                          variant="outline"
                          size="sm"
                        >
                          Remove
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Actions */}
            <div className="flex justify-end gap-3 pt-6 border-t">
              {onCancel && (
                <Button type="button" variant="outline" onClick={onCancel}>
                  Cancel
                </Button>
              )}

              <Button type="submit" disabled={loading}>
                {loading ? 'Saving...' : (meeting ? 'Update Meeting' : 'Create Meeting')}
              </Button>
            </div>

          </form>
        </CardContent>
      </Card>
    </div>
  )
}

'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { useAuth } from '@/lib/auth-context'
import { Navbar } from '@/components/navbar'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { 
  Calendar, 
  Clock, 
  Users, 
  FileText, 
  Mic, 
  Download, 
  Play, 
  Pause,
  Upload,
  Tag,
  CheckCircle,
  Circle,
  X,
  FileAudio,
  AlertCircle,
  CheckCircle2,
  Video
} from 'lucide-react'
import { format } from 'date-fns'
import { MeetingsAPI, AIAPI, FileUploadAPI, TagsAPI, CalendarAPI } from '@/lib/api'
import FileUpload from '@/components/FileUpload'
import MeetingChatBot from '@/components/MeetingChatBot'
import toast from 'react-hot-toast'

interface MeetingDetail {
  id: string
  title: string
  description?: string
  start_time: string
  end_time: string
  status: string
  platform_link?: string
  organizer_name: string
  client_name: string
  participants: Array<{
    id: string
    name: string
    email?: string
    is_speaker: boolean
  }>
  summary?: {
    id: string
    summary_short?: string
    summary_long?: string
    action_items?: Array<{
      id: string
      text: string
      assignee?: string
      due_date?: string
      completed: boolean
    }>
  }
  tags: Array<{
    id: string
    tag_name: string
    source: 'manual' | 'auto'
    score: number
  }>
  transcripts: Array<{
    id: string
    speaker_label: string
    start_time: number
    end_time: number
    text: string
    confidence?: number
  }>
  recordings: Array<{
    id: string
    s3_url?: string
    local_path?: string
    duration_seconds?: number
  }>
}

export default function MeetingDetailPage({ params }: { params: { id: string } }) {
  const { user, loading } = useAuth()
  const router = useRouter()
  const [meeting, setMeeting] = useState<MeetingDetail | null>(null)
  const [loadingMeeting, setLoadingMeeting] = useState(true)
  const [activeTab, setActiveTab] = useState('overview')
  const [isTranscribing, setIsTranscribing] = useState(false)
  const [isSummarizing, setIsSummarizing] = useState(false)
  const [isDragOver, setIsDragOver] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [uploadedFile, setUploadedFile] = useState<File | null>(null)
  const [newTag, setNewTag] = useState('')
  const [pipelineStatus, setPipelineStatus] = useState<{
    status?: string
    last_step?: string
    updated_at?: string
    error_message?: string | null
    steps_run?: string[]
  } | null>(null)
  const [isRunningPipeline, setIsRunningPipeline] = useState(false)
  const [isSyncingRecordings, setIsSyncingRecordings] = useState(false)
  const [zoomConnected, setZoomConnected] = useState(false)

  // Helper function to filter transcripts by confidence
  const getFilteredTranscripts = () => {
    if (!meeting?.transcripts) return []
    return meeting.transcripts.filter(segment => !segment.confidence || segment.confidence >= -0.3)
  }

  useEffect(() => {
    if (!loading && !user) {
      router.push('/login')
    }
  }, [user, loading, router])

  useEffect(() => {
    if (user && params.id) {
      fetchMeeting()
      fetchPipelineStatus()
      checkZoomConnection()
    }
  }, [user, params.id])

  const checkZoomConnection = async () => {
    if (user && (user.role === 'organizer' || user.role === 'admin')) {
      try {
        const status = await CalendarAPI.getZoomStatus()
        if (status.success && status.status?.connected && !status.status?.expired) {
          setZoomConnected(true)
        }
      } catch (error) {
        console.error('Failed to check Zoom status:', error)
      }
    }
  }

  const handleSyncZoomRecordings = async () => {
    try {
      setIsSyncingRecordings(true)
      const result = await CalendarAPI.syncMeetingRecordings(params.id)
      
      if (result.success) {
        const count = result.downloaded_count || 0
        if (count > 0) {
          toast.success(`Downloaded ${count} recording(s) from Zoom. AI processing started.`)
        } else {
          // Show info message instead of success for no recordings
          const message = result.message || 'No new recordings found.'
          toast(message, { duration: 4000, icon: 'ℹ️' })
        }
        // Refresh meeting data
        await fetchMeeting()
        await fetchPipelineStatus()
      } else {
        // Show error message from backend
        const errorMsg = result.error || 'Failed to sync recordings'
        toast.error(errorMsg, { duration: 5000 })
      }
    } catch (error: any) {
      console.error('Failed to sync recordings:', error)
      const errorMsg = error.response?.data?.error || error.message || 'Failed to sync recordings from Zoom'
      toast.error(errorMsg, { duration: 5000 })
    } finally {
      setIsSyncingRecordings(false)
    }
  }

  const fetchMeeting = async () => {
    try {
      setLoadingMeeting(true)
      const response = await MeetingsAPI.getMeeting(params.id)
      
      // Handle the API response structure: {success: true, meeting: {...}, participants: [...], ...}
      if (response.success && response.meeting) {
        // Parse action_items if it's a JSON string
        let parsedSummary = response.summary
        if (parsedSummary?.action_items && typeof parsedSummary.action_items === 'string') {
          try {
            parsedSummary = {
              ...parsedSummary,
              action_items: JSON.parse(parsedSummary.action_items)
            }
          } catch (e) {
            console.error('Failed to parse action_items:', e)
            parsedSummary = {
              ...parsedSummary,
              action_items: []
            }
          }
        }
        
        setMeeting({
          ...response.meeting,
          participants: response.participants || [],
          summary: parsedSummary,
          tags: response.tags || [],
          transcripts: response.transcripts || [],
          recordings: response.recordings || []
        })
      } else {
        throw new Error('Invalid response format')
      }
    } catch (error) {
      console.error('Failed to fetch meeting:', error)
      toast.error('Failed to load meeting details')
      router.push('/meetings')
    } finally {
      setLoadingMeeting(false)
    }
  }

  const fetchPipelineStatus = async () => {
    try {
      const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api'
      const res = await fetch(`${baseUrl}/processing/pipeline-status/${params.id}`, {
        headers: {
          Authorization: `Bearer ${localStorage.getItem('token') || ''}`,
        },
      })
      if (!res.ok) {
        return
      }
      const data = await res.json()
      setPipelineStatus(data.pipeline || null)
    } catch (error) {
      console.error('Failed to fetch pipeline status:', error)
    }
  }

  const handleTranscribe = async () => {
    try {
      setIsTranscribing(true)
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api'}/ai/transcribe/${params.id}`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
          'Content-Type': 'application/json'
        }
      })
      
      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.detail || 'Transcription failed')
      }
      
      const result = await response.json()
      toast.success('Transcription completed successfully!')
      fetchMeeting()
    } catch (error) {
      console.error('Failed to transcribe:', error)
      toast.error(`Failed to transcribe: ${error instanceof Error ? error.message : 'Unknown error'}`)
    } finally {
      setIsTranscribing(false)
    }
  }

  const handleSummarize = async (style: 'short' | 'long' | 'bullet' = 'short') => {
    try {
      setIsSummarizing(true)
      await AIAPI.summarize(params.id)
      toast.success('Summary generated successfully!')
      fetchMeeting()
    } catch (error) {
      console.error('Failed to generate summary:', error)
      toast.error('Failed to generate summary')
    } finally {
      setIsSummarizing(false)
    }
  }

  const handleRunPipeline = async () => {
    try {
      setIsRunningPipeline(true)
      const baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api'
      const res = await fetch(`${baseUrl}/processing/run-pipeline/${params.id}`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${localStorage.getItem('token') || ''}`,
          'Content-Type': 'application/json',
        },
      })
      const data = await res.json()
      if (!res.ok || !data.success) {
        throw new Error(data.detail || data.error || 'Pipeline failed')
      }
      toast.success('AI pipeline completed successfully!')
      await fetchMeeting()
      await fetchPipelineStatus()
    } catch (error) {
      console.error('Failed to run AI pipeline:', error)
      toast.error(
        `Failed to run AI pipeline: ${
          error instanceof Error ? error.message : 'Unknown error'
        }`,
      )
    } finally {
      setIsRunningPipeline(false)
    }
  }

  const handleDownloadRecording = async () => {
    try {
      if (meeting.recordings && meeting.recordings.length > 0) {
        const recording = meeting.recordings[0]
        const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api'}/files/download/${recording.id}`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          }
        })
        
        if (response.ok) {
          const blob = await response.blob()
          const url = window.URL.createObjectURL(blob)
          const a = document.createElement('a')
          a.href = url
          a.download = `recording-${recording.id}.mp3`
          document.body.appendChild(a)
          a.click()
          window.URL.revokeObjectURL(url)
          document.body.removeChild(a)
          toast.success('Recording downloaded!')
        } else {
          throw new Error('Download failed')
        }
      } else {
        toast.error('No recording available to download')
      }
    } catch (error) {
      console.error('Failed to download recording:', error)
      toast.error('Failed to download recording')
    }
  }

  const handleRemoveRecording = async () => {
    try {
      if (meeting.recordings && meeting.recordings.length > 0) {
        const recording = meeting.recordings[0]
        const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api'}/files/delete/${recording.id}`, {
          method: 'DELETE',
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          }
        })
        
        if (response.ok) {
          toast.success('Recording removed!')
          fetchMeeting()
        } else {
          throw new Error('Remove failed')
        }
      } else {
        toast.error('No recording available to remove')
      }
    } catch (error) {
      console.error('Failed to remove recording:', error)
      toast.error('Failed to remove recording')
    }
  }

  const handleUploadRecording = async (file: File) => {
    try {
      setIsUploading(true)
      setUploadProgress(0)
      setUploadedFile(file)
      
      // Determine file type based on file extension
      const getFileType = (fileName: string): 'audio' | 'video' | 'document' => {
        const extension = fileName.toLowerCase().split('.').pop()
        if (['mp3', 'wav', 'm4a', 'aac', 'ogg', 'webm'].includes(extension || '')) return 'audio'
        if (['mp4', 'mov', 'avi', 'mkv', 'webm'].includes(extension || '')) return 'video'
        return 'document'
      }
      
      const fileType = getFileType(file.name)
      
      const formData = new FormData()
      formData.append('recording', file)
      formData.append('file_type', fileType)
      
      // Simulate progress for better UX
      const progressInterval = setInterval(() => {
        setUploadProgress(prev => {
          if (prev >= 90) {
            clearInterval(progressInterval)
            return prev
          }
          return prev + Math.random() * 10
        })
      }, 200)
      
      await FileUploadAPI.uploadFile(file, params.id, 'audio')
      
      clearInterval(progressInterval)
      setUploadProgress(100)
      
      toast.success('Recording uploaded successfully!')
      fetchMeeting()
      
      // Reset states after a delay
      setTimeout(() => {
        setIsUploading(false)
        setUploadProgress(0)
        setUploadedFile(null)
      }, 2000)
    } catch (error) {
      console.error('Failed to upload recording:', error)
      toast.error('Failed to upload recording')
      setIsUploading(false)
      setUploadProgress(0)
      setUploadedFile(null)
    }
  }

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(true)
  }

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(false)
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(false)
    
    const files = Array.from(e.dataTransfer.files)
    const audioFile = files.find(file => file.type.startsWith('audio/'))
    
    if (audioFile) {
      handleUploadRecording(audioFile)
    } else {
      toast.error('Please upload an audio file')
    }
  }

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  if (loading || loadingMeeting) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="animate-pulse">
            <div className="h-8 bg-gray-200 rounded w-1/3 mb-6"></div>
            <div className="h-64 bg-gray-200 rounded-lg"></div>
          </div>
        </div>
      </div>
    )
  }

  if (!meeting) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="text-center">
            <h1 className="text-2xl font-bold text-gray-900 mb-4">Meeting not found</h1>
            <Button onClick={() => router.push('/meetings')}>
              Back to Meetings
            </Button>
          </div>
        </div>
      </div>
    )
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'bg-green-100 text-green-800'
      case 'scheduled':
        return 'bg-blue-100 text-blue-800'
      case 'in_progress':
        return 'bg-yellow-100 text-yellow-800'
      case 'cancelled':
        return 'bg-red-100 text-red-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="flex justify-between items-start mb-8">
          <div>
            <div className="flex items-center space-x-3 mb-2">
              <h1 className="text-3xl font-bold text-gray-900">{meeting.title}</h1>
              <Badge className={getStatusColor(meeting.status || 'scheduled')}>
                {(meeting.status || 'scheduled').replace('_', ' ')}
              </Badge>
            </div>
            <p className="text-gray-600">{meeting.description || 'No description available'}</p>
            <div className="flex items-center space-x-6 mt-4 text-sm text-gray-500">
              <div className="flex items-center">
                <Calendar className="h-4 w-4 mr-1" />
                {meeting.start_time ? format(new Date(meeting.start_time), 'MMM dd, yyyy') : 'Date not available'}
              </div>
              <div className="flex items-center">
                <Clock className="h-4 w-4 mr-1" />
                {meeting.start_time && meeting.end_time ? 
                  `${format(new Date(meeting.start_time), 'h:mm a')} - ${format(new Date(meeting.end_time), 'h:mm a')}` : 
                  'Time not available'
                }
              </div>
              <div className="flex items-center">
                <Users className="h-4 w-4 mr-1" />
                {meeting.participants?.length || 0} participants
              </div>
            </div>
          </div>
          <div className="flex space-x-3">
            <Button variant="outline" onClick={() => router.push('/meetings')}>
              Back to Meetings
            </Button>
            {meeting.platform_link && (
              <>
                <Button onClick={() => window.open(meeting.platform_link, '_blank')}>
                  <Video className="h-4 w-4 mr-2" />
                  Join Zoom Meeting
                </Button>
                <Button
                  variant="outline"
                  onClick={() => {
                    navigator.clipboard.writeText(meeting.platform_link)
                    toast.success('Zoom link copied to clipboard!')
                  }}
                  title="Copy Zoom link"
                >
                  Copy Link
                </Button>
              </>
            )}
          </div>
        </div>

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList className="grid w-full grid-cols-5">
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="transcript">Transcript</TabsTrigger>
            <TabsTrigger value="summary">Summary</TabsTrigger>
            <TabsTrigger value="chat">Chat</TabsTrigger>
            <TabsTrigger value="participants">Participants</TabsTrigger>
          </TabsList>

          {/* Overview Tab */}
          <TabsContent value="overview" className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Recording Section */}
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle className="flex items-center">
                        <Mic className="h-5 w-5 mr-2" />
                        Recording
                      </CardTitle>
                      <CardDescription>
                        Upload audio recordings of your meeting for AI processing
                      </CardDescription>
                    </div>
                    {/* Sync from Zoom Button */}
                    {zoomConnected && meeting.platform_link && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={handleSyncZoomRecordings}
                        disabled={isSyncingRecordings}
                        className="border-blue-300 text-blue-700 hover:bg-blue-50"
                      >
                        {isSyncingRecordings ? (
                          <>
                            <div className="animate-spin rounded-full h-4 w-4 border-2 border-blue-500 border-t-transparent mr-2"></div>
                            Syncing...
                          </>
                        ) : (
                          <>
                            <Video className="h-4 w-4 mr-2" />
                            Sync from Zoom
                          </>
                        )}
                      </Button>
                    )}
                  </div>
                </CardHeader>
                <CardContent>
                  {(!meeting.recordings || meeting.recordings.length === 0) ? (
                    <div className="space-y-6">
                      {/* Sync from Zoom Option (if Zoom meeting) */}
                      {zoomConnected && meeting.platform_link && (
                        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                          <div className="flex items-center justify-between">
                            <div className="flex items-center space-x-3">
                              <Video className="h-5 w-5 text-blue-600" />
                              <div>
                                <p className="font-medium text-blue-900">Recorded in Zoom?</p>
                                <p className="text-sm text-blue-700">Sync recordings directly from your Zoom meeting</p>
                              </div>
                            </div>
                            <Button
                              onClick={handleSyncZoomRecordings}
                              disabled={isSyncingRecordings}
                              className="bg-blue-600 hover:bg-blue-700"
                            >
                              {isSyncingRecordings ? (
                                <>
                                  <div className="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent mr-2"></div>
                                  Syncing...
                                </>
                              ) : (
                                <>
                                  <Video className="h-4 w-4 mr-2" />
                                  Sync from Zoom
                                </>
                              )}
                            </Button>
                          </div>
                        </div>
                      )}
                      
                      {/* Upload Area */}
                      <div
                        className={`relative border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
                          isDragOver
                            ? 'border-blue-400 bg-blue-50'
                            : 'border-gray-300 hover:border-gray-400'
                        } ${isUploading ? 'pointer-events-none opacity-50' : ''}`}
                        onDragOver={handleDragOver}
                        onDragLeave={handleDragLeave}
                        onDrop={handleDrop}
                      >
                        <div className="flex flex-col items-center space-y-4">
                          {isUploading ? (
                            <>
                              <div className="relative">
                                <FileAudio className="h-12 w-12 text-blue-500" />
                                <div className="absolute -top-1 -right-1">
                                  <div className="animate-spin rounded-full h-6 w-6 border-2 border-blue-500 border-t-transparent"></div>
                                </div>
                              </div>
                              <div className="space-y-2">
                                <p className="text-lg font-medium text-gray-900">Uploading...</p>
                                <p className="text-sm text-gray-500">{uploadedFile?.name}</p>
                                <div className="w-64 bg-gray-200 rounded-full h-2">
                                  <div 
                                    className="bg-blue-500 h-2 rounded-full transition-all duration-300"
                                    style={{ width: `${uploadProgress}%` }}
                                  ></div>
                                </div>
                                <p className="text-xs text-gray-400">{Math.round(uploadProgress)}% complete</p>
                              </div>
                            </>
                          ) : (
                            <>
                              <div className="p-4 bg-gray-100 rounded-full">
                                <Upload className="h-8 w-8 text-gray-400" />
                              </div>
                              <div className="space-y-2">
                                <p className="text-lg font-medium text-gray-900">
                                  Drop your recording here
                                </p>
                                <p className="text-sm text-gray-500">
                                  or click to browse files
                                </p>
                                <p className="text-xs text-gray-400">
                                  Supports MP3, WAV, M4A, and other audio formats
                                </p>
                              </div>
                            </>
                          )}
                        </div>
                        
                        <input
                          type="file"
                          accept="audio/*"
                          onChange={(e) => {
                            const file = e.target.files?.[0]
                            if (file) handleUploadRecording(file)
                          }}
                          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                          disabled={isUploading}
                        />
                      </div>

                      {/* Upload Tips */}
                      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                        <div className="flex items-start space-x-3">
                          <AlertCircle className="h-5 w-5 text-blue-500 mt-0.5 flex-shrink-0" />
                          <div className="text-sm">
                            <p className="font-medium text-blue-900 mb-1">Upload Tips:</p>
                            <ul className="text-blue-700 space-y-1">
                              <li>• Use high-quality recordings for better transcription accuracy</li>
                              <li>• Ensure clear speech and minimal background noise</li>
                              <li>• Supported formats: MP3, WAV, M4A, AAC, OGG</li>
                              <li>• Maximum file size: 100MB</li>
                            </ul>
                          </div>
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {/* Recording Info */}
                      <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                        <div className="flex items-start space-x-3">
                          <CheckCircle2 className="h-5 w-5 text-green-500 mt-0.5 flex-shrink-0" />
                          <div className="flex-1">
                            <div className="flex items-center justify-between">
                              <div>
                                <p className="font-medium text-green-900">Recording Available</p>
                                <p className="text-sm text-green-700">
                                  Duration: {meeting.recordings && meeting.recordings[0] && meeting.recordings[0].duration_seconds 
                                    ? `${Math.floor(meeting.recordings[0].duration_seconds / 60)}:${(meeting.recordings[0].duration_seconds % 60).toString().padStart(2, '0')}`
                                    : 'Unknown'
                                  }
                                </p>
                              </div>
                              <Badge variant="outline" className="text-green-700 border-green-300">
                                Ready
                              </Badge>
                            </div>
                          </div>
                        </div>
                      </div>

                      {/* Action Buttons */}
                      <div className="space-y-3">
                        <div className="flex flex-wrap gap-3">
                          <Button
                            onClick={handleTranscribe}
                            disabled={isTranscribing || meeting.transcripts.length > 0}
                            className="flex-1 min-w-[120px]"
                          >
                            {isTranscribing ? (
                              <>
                                <div className="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent mr-2"></div>
                                Transcribing...
                              </>
                            ) : (
                              <>
                                <FileText className="h-4 w-4 mr-2" />
                                {meeting.transcripts.length > 0 ? 'Re-transcribe' : 'Transcribe'}
                              </>
                            )}
                          </Button>
                          
                          <Button 
                            variant="outline" 
                            className="flex-1 min-w-[120px]"
                            onClick={handleDownloadRecording}
                            disabled={!meeting.recordings || meeting.recordings.length === 0}
                          >
                            <Download className="h-4 w-4 mr-2" />
                            Download
                          </Button>
                          
                          <Button 
                            variant="outline" 
                            size="sm" 
                            className="text-red-600 hover:text-red-700 hover:bg-red-50"
                            onClick={handleRemoveRecording}
                            disabled={!meeting.recordings || meeting.recordings.length === 0}
                          >
                            <X className="h-4 w-4 mr-2" />
                            Remove
                          </Button>
                        </div>

                        {/* Sync More Recordings from Zoom */}
                        {zoomConnected && meeting.platform_link && (
                          <Button
                            variant="outline"
                            className="w-full border-blue-300 text-blue-700 hover:bg-blue-50"
                            onClick={handleSyncZoomRecordings}
                            disabled={isSyncingRecordings}
                          >
                            {isSyncingRecordings ? (
                              <>
                                <div className="animate-spin rounded-full h-4 w-4 border-2 border-blue-500 border-t-transparent mr-2"></div>
                                Syncing from Zoom...
                              </>
                            ) : (
                              <>
                                <Video className="h-4 w-4 mr-2" />
                                Sync More from Zoom
                              </>
                            )}
                          </Button>
                        )}
                      </div>

                      {/* Transcription Status */}
                      {meeting.transcripts.length > 0 && (
                        <div className="bg-gray-50 border border-gray-200 rounded-lg p-3">
                          <div className="flex items-center justify-between">
                            <div className="flex items-center space-x-2">
                              <CheckCircle2 className="h-4 w-4 text-green-500" />
                              <span className="text-sm font-medium text-gray-900">
                                Transcription Complete
                              </span>
                            </div>
                            <Badge variant="secondary">
                              {getFilteredTranscripts().length} segments
                            </Badge>
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </CardContent>
              </Card>

              {/* AI Actions */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center">
                    <FileText className="h-5 w-5 mr-2" />
                    AI Processing
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-medium">Transcription</p>
                        <p className="text-sm text-gray-500">
                          {meeting.transcripts.length > 0 
                            ? `${getFilteredTranscripts().length} segments transcribed`
                            : 'No transcription available'
                          }
                        </p>
                      </div>
                      <Badge variant={meeting.transcripts.length > 0 ? 'default' : 'secondary'}>
                        {meeting.transcripts.length > 0 ? 'Complete' : 'Pending'}
                      </Badge>
                    </div>

                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-medium">Summary</p>
                        <p className="text-sm text-gray-500">
                          {meeting.summary ? 'Summary generated' : 'No summary available'}
                        </p>
                      </div>
                      <div className="flex space-x-2">
                        <Button
                          size="sm"
                          onClick={() => handleSummarize('short')}
                          disabled={isSummarizing || meeting.transcripts.length === 0}
                        >
                          {isSummarizing ? 'Generating...' : 'Generate'}
                        </Button>
                      </div>
                    </div>

                      <div className="flex items-center justify-between pt-4 border-t">
                        <div>
                          <p className="font-medium">AI Pipeline</p>
                          <p className="text-sm text-gray-500">
                            {pipelineStatus?.status
                              ? `Status: ${pipelineStatus.status}${
                                  pipelineStatus.last_step
                                    ? ` (last step: ${pipelineStatus.last_step})`
                                    : ''
                                }`
                              : 'Run the full AI pipeline for this meeting'}
                          </p>
                        </div>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={handleRunPipeline}
                          disabled={isRunningPipeline || meeting.transcripts.length === 0}
                        >
                          {isRunningPipeline ? 'Running...' : 'Run Pipeline'}
                        </Button>
                      </div>
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* File Upload */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center">
                  <Upload className="h-5 w-5 mr-2" />
                  Upload Files
                </CardTitle>
                <CardDescription>
                  Upload audio, video, or document files for AI processing
                </CardDescription>
              </CardHeader>
              <CardContent>
                <FileUpload
                  meetingId={meeting.id}
                  onUploadComplete={() => {
                    toast.success('File uploaded successfully!')
                    fetchMeeting()
                  }}
                  onUploadError={(error) => {
                    toast.error(`Upload failed: ${error}`)
                  }}
                />
              </CardContent>
            </Card>

            {/* Tags */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center">
                  <Tag className="h-5 w-5 mr-2" />
                  Tags
                </CardTitle>
                <CardDescription>
                  Automatic tags are generated by AI; organizers and admins can add manual tags.
                </CardDescription>
              </CardHeader>
              <CardContent>
                {/* Manual Tag Input (organizer/admin only) */}
                {user && user.role !== 'customer' && (
                  <div className="mb-4 flex space-x-2">
                    <input
                      type="text"
                      value={newTag}
                      onChange={(e) => setNewTag(e.target.value)}
                      placeholder="Add a tag (e.g. EV, strategy, onboarding)"
                      className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                    <Button
                      disabled={!newTag.trim()}
                      onClick={async () => {
                        try {
                          await TagsAPI.createManualTag(meeting.id, newTag.trim())
                          setNewTag('')
                          toast.success('Tag added')
                          fetchMeeting()
                        } catch (error) {
                          console.error('Failed to add tag:', error)
                          toast.error('Failed to add tag')
                        }
                      }}
                    >
                      Add
                    </Button>
                  </div>
                )}

                {/* Tag lists */}
                {meeting.tags.length === 0 ? (
                  <p className="text-sm text-gray-500">No tags yet.</p>
                ) : (
                  <div className="space-y-3">
                    <div className="flex flex-wrap gap-2">
                      {meeting.tags.map((tag) => {
                        const isManual = tag.source === 'manual'
                        return (
                          <div
                            key={tag.id}
                            className="inline-flex items-center space-x-1 px-2 py-1 border rounded-full text-xs bg-gray-50"
                          >
                            <span>{tag.tag_name}</span>
                            <span className="text-gray-400">
                              {isManual ? '(manual)' : '(AI)'}
                            </span>
                            {isManual && user && user.role !== 'customer' && (
                              <button
                                type="button"
                                onClick={async () => {
                                  try {
                                    await TagsAPI.deleteTag(tag.id)
                                    toast.success('Tag removed')
                                    fetchMeeting()
                                  } catch (error) {
                                    console.error('Failed to delete tag:', error)
                                    toast.error('Failed to delete tag')
                                  }
                                }}
                                className="ml-1 text-gray-400 hover:text-red-500"
                              >
                                <X className="h-3 w-3" />
                              </button>
                            )}
                          </div>
                        )
                      })}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Transcript Tab */}
          <TabsContent value="transcript">
            <Card>
              <CardHeader>
                <CardTitle>Meeting Transcript</CardTitle>
                <CardDescription>
                  {meeting.transcripts.length > 0 
                    ? 'Click on any segment to jump to that time'
                    : 'No transcript available. Upload a recording and transcribe it first.'
                  }
                </CardDescription>
              </CardHeader>
              <CardContent>
                {getFilteredTranscripts().length === 0 ? (
                  <div className="text-center py-12">
                    <FileText className="h-12 w-12 mx-auto mb-4 text-gray-300" />
                    <p className="text-gray-500">No transcript available</p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {getFilteredTranscripts().map((segment, index) => {
                        // Clean up speaker label to show just "Speaker" instead of "Speaker_0", "Speaker_1", etc.
                        const cleanSpeakerLabel = segment.speaker_label?.replace(/_\d+$/, '') || 'Speaker'
                        
                        return (
                          <div 
                            key={segment.id}
                            className="p-4 border rounded-lg hover:bg-gray-50 cursor-pointer"
                            onClick={() => {
                              // In a real app, this would seek to the time in the audio player
                              console.log(`Seek to ${segment.start_time}s`)
                            }}
                          >
                            <div className="flex items-start space-x-3">
                              <div className="flex-shrink-0">
                                <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center">
                                  <span className="text-xs font-medium text-primary-600">
                                    {cleanSpeakerLabel?.charAt(0) || 'S'}
                                  </span>
                                </div>
                              </div>
                              <div className="flex-1 min-w-0">
                                <div className="flex items-center space-x-2 mb-1">
                                  <span className="text-sm font-medium text-gray-900">
                                    {cleanSpeakerLabel}
                                  </span>
                                  <span className="text-xs text-gray-500">
                                    {Math.floor(segment.start_time / 60)}:{(segment.start_time % 60).toFixed(0).padStart(2, '0')}
                                  </span>
                                </div>
                                <p className="text-gray-700">{segment.text}</p>
                              </div>
                            </div>
                          </div>
                        )
                      })}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Summary Tab */}
          <TabsContent value="summary">
            <div className="space-y-6">
              {meeting.summary ? (
                <>
                  {meeting.summary.summary_short && (
                    <Card>
                      <CardHeader>
                        <CardTitle>Short Summary</CardTitle>
                      </CardHeader>
                      <CardContent>
                        <p className="text-gray-700 whitespace-pre-wrap">
                          {meeting.summary.summary_short}
                        </p>
                      </CardContent>
                    </Card>
                  )}

                  {meeting.summary.action_items && 
                   Array.isArray(meeting.summary.action_items) && 
                   meeting.summary.action_items.length > 0 && (
                    <Card>
                      <CardHeader>
                        <CardTitle>Action Items</CardTitle>
                      </CardHeader>
                      <CardContent>
                        <div className="space-y-3">
                          {meeting.summary.action_items.map((item: any, index: number) => (
                            <div key={index} className="flex items-start space-x-3">
                              <div className="flex-shrink-0 mt-1">
                                {item.completed ? (
                                  <CheckCircle className="h-5 w-5 text-green-500" />
                                ) : (
                                  <Circle className="h-5 w-5 text-gray-300" />
                                )}
                              </div>
                              <div className="flex-1">
                                <p className="text-gray-900">{item.text}</p>
                                {(item.assignee || item.due_date) && (
                                  <div className="mt-1 text-sm text-gray-500">
                                    {item.assignee && <span>Assigned to: {item.assignee}</span>}
                                    {item.assignee && item.due_date && <span> • </span>}
                                    {item.due_date && <span>Due: {item.due_date}</span>}
                                  </div>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      </CardContent>
                    </Card>
                  )}
                </>
              ) : (
                <Card>
                  <CardContent className="text-center py-12">
                    <FileText className="h-12 w-12 mx-auto mb-4 text-gray-300" />
                    <p className="text-gray-500 mb-4">No summary available</p>
                    <Button
                      onClick={() => handleSummarize('short')}
                      disabled={isSummarizing || meeting.transcripts.length === 0}
                    >
                      {isSummarizing ? 'Generating...' : 'Generate Summary'}
                    </Button>
                  </CardContent>
                </Card>
              )}
            </div>
          </TabsContent>

          {/* Chat Tab */}
          <TabsContent value="chat">
            <MeetingChatBot
              meetingId={meeting.id}
              hasTranscript={meeting.transcripts.length > 0}
              hasSummary={!!meeting.summary}
            />
          </TabsContent>

          {/* Participants Tab */}
          <TabsContent value="participants">
            <Card>
              <CardHeader>
                <CardTitle>Meeting Participants</CardTitle>
                <CardDescription>
                  {meeting.participants.length} people attended this meeting
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {meeting.participants.map((participant) => (
                    <div key={participant.id} className="flex items-center space-x-3 p-3 border rounded-lg">
                      <div className="w-10 h-10 bg-primary-100 rounded-full flex items-center justify-center">
                        <span className="text-sm font-medium text-primary-600">
                          {participant.name.charAt(0).toUpperCase()}
                        </span>
                      </div>
                      <div className="flex-1">
                        <p className="font-medium text-gray-900">{participant.name}</p>
                        {participant.email && (
                          <p className="text-sm text-gray-500">{participant.email}</p>
                        )}
                      </div>
                      {participant.is_speaker && (
                        <Badge variant="outline">Speaker</Badge>
                      )}
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  )
}

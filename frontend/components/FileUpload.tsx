'use client'

import { useState, useRef } from 'react'
import { FileUploadAPI } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Upload, File, Video, Music, FileText, X, CheckCircle, AlertCircle } from 'lucide-react'
import toast from 'react-hot-toast'

interface FileUploadProps {
  meetingId: string
  onUploadComplete?: (file: any) => void
  onUploadError?: (error: string) => void
}

interface UploadedFile {
  id: string
  name: string
  type: 'audio' | 'video' | 'document'
  size: number
  status: 'uploading' | 'completed' | 'error'
  progress: number
  error?: string
}

export default function FileUpload({ meetingId, onUploadComplete, onUploadError }: FileUploadProps) {
  const [uploadedFiles, setUploadedFiles] = useState<UploadedFile[]>([])
  const [isDragOver, setIsDragOver] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const acceptedFileTypes = {
    audio: ['.m4a', '.mp3', '.wav', '.aac'],
    video: ['.mp4', '.mov', '.avi', '.mkv'],
    document: ['.txt', '.pdf', '.doc', '.docx']
  }

  const getFileType = (fileName: string): 'audio' | 'video' | 'document' => {
    const extension = fileName.toLowerCase().split('.').pop()
    
    if (acceptedFileTypes.audio.includes(`.${extension}`)) return 'audio'
    if (acceptedFileTypes.video.includes(`.${extension}`)) return 'video'
    return 'document'
  }

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  const handleFileSelect = (files: FileList | null) => {
    if (!files) return

    Array.from(files).forEach(file => {
      const fileType = getFileType(file.name)
      const fileId = Math.random().toString(36).substr(2, 9)
      
      const newFile: UploadedFile = {
        id: fileId,
        name: file.name,
        type: fileType,
        size: file.size,
        status: 'uploading',
        progress: 0
      }

      setUploadedFiles(prev => [...prev, newFile])
      uploadFile(file, fileId, fileType)
    })
  }

  const uploadFile = async (file: File, fileId: string, fileType: 'audio' | 'video' | 'document') => {
    try {
      const response = await FileUploadAPI.uploadFile(file, meetingId, fileType)
      
      setUploadedFiles(prev => prev.map(f => 
        f.id === fileId 
          ? { ...f, status: 'completed', progress: 100 }
          : f
      ))

      onUploadComplete?.(response)
      toast.success(`${file.name} uploaded successfully`)
    } catch (error: any) {
      console.error('Upload error:', error)
      
      setUploadedFiles(prev => prev.map(f => 
        f.id === fileId 
          ? { ...f, status: 'error', error: error.message }
          : f
      ))

      onUploadError?.(error.message)
      toast.error(`Failed to upload ${file.name}`)
    }
  }

  const removeFile = (fileId: string) => {
    setUploadedFiles(prev => prev.filter(f => f.id !== fileId))
  }

  const getFileIcon = (type: string) => {
    switch (type) {
      case 'audio': return <Music className="h-5 w-5 text-blue-500" />
      case 'video': return <Video className="h-5 w-5 text-red-500" />
      case 'document': return <FileText className="h-5 w-5 text-green-500" />
      default: return <File className="h-5 w-5 text-gray-500" />
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed': return <CheckCircle className="h-4 w-4 text-green-500" />
      case 'error': return <AlertCircle className="h-4 w-4 text-red-500" />
      default: return <div className="h-4 w-4 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
    }
  }

  return (
    <div className="space-y-4">
      {/* Upload Area */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Upload className="h-5 w-5" />
            Upload Meeting Files
          </CardTitle>
          <CardDescription>
            Upload audio, video, or document files for AI processing
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div
            className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
              isDragOver 
                ? 'border-blue-500 bg-blue-50' 
                : 'border-gray-300 hover:border-gray-400'
            }`}
            onDragOver={(e) => {
              e.preventDefault()
              setIsDragOver(true)
            }}
            onDragLeave={() => setIsDragOver(false)}
            onDrop={(e) => {
              e.preventDefault()
              setIsDragOver(false)
              handleFileSelect(e.dataTransfer.files)
            }}
          >
            <Upload className="h-12 w-12 mx-auto mb-4 text-gray-400" />
            <p className="text-lg font-medium text-gray-900 mb-2">
              Drag and drop files here, or click to select
            </p>
            <p className="text-sm text-gray-500 mb-4">
              Supports: MP4, M4A, MP3, PDF, TXT, DOC files
            </p>
            <Button
              onClick={() => fileInputRef.current?.click()}
              variant="outline"
            >
              Choose Files
            </Button>
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept=".mp4,.m4a,.mp3,.wav,.aac,.mov,.avi,.mkv,.txt,.pdf,.doc,.docx"
              onChange={(e) => handleFileSelect(e.target.files)}
              className="hidden"
            />
          </div>
        </CardContent>
      </Card>

      {/* Uploaded Files */}
      {uploadedFiles.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Uploaded Files</CardTitle>
            <CardDescription>
              Files are being processed for AI analysis
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {uploadedFiles.map((file) => (
                <div key={file.id} className="flex items-center justify-between p-3 border rounded-lg">
                  <div className="flex items-center gap-3">
                    {getFileIcon(file.type)}
                    <div>
                      <p className="font-medium">{file.name}</p>
                      <p className="text-sm text-gray-500">
                        {formatFileSize(file.size)} • {file.type.toUpperCase()}
                      </p>
                      {file.status === 'uploading' && (
                        <div className="w-full bg-gray-200 rounded-full h-2 mt-2">
                          <div 
                            className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                            style={{ width: `${file.progress}%` }}
                          />
                        </div>
                      )}
                      {file.error && (
                        <p className="text-sm text-red-500 mt-1">{file.error}</p>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {getStatusIcon(file.status)}
                    <Button
                      onClick={() => removeFile(file.id)}
                      variant="outline"
                      size="sm"
                    >
                      <X className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Supported File Types Info */}
      <Card>
        <CardHeader>
          <CardTitle>Supported File Types</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="text-center">
              <Music className="h-8 w-8 mx-auto mb-2 text-blue-500" />
              <h4 className="font-medium">Audio Files</h4>
              <p className="text-sm text-gray-500">M4A, MP3, WAV, AAC</p>
              <p className="text-xs text-gray-400 mt-1">For transcription</p>
            </div>
            <div className="text-center">
              <Video className="h-8 w-8 mx-auto mb-2 text-red-500" />
              <h4 className="font-medium">Video Files</h4>
              <p className="text-sm text-gray-500">MP4, MOV, AVI, MKV</p>
              <p className="text-xs text-gray-400 mt-1">For analysis</p>
            </div>
            <div className="text-center">
              <FileText className="h-8 w-8 mx-auto mb-2 text-green-500" />
              <h4 className="font-medium">Documents</h4>
              <p className="text-sm text-gray-500">TXT, PDF, DOC, DOCX</p>
              <p className="text-xs text-gray-400 mt-1">For reference</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

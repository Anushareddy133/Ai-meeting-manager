'use client'

import { useState, useRef, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { MessageCircle, Send, Loader2, AlertCircle } from 'lucide-react'
import { AIAPI } from '@/lib/api'
import toast from 'react-hot-toast'

interface Message {
  role: 'user' | 'assistant'
  content: string
}

interface MeetingChatBotProps {
  meetingId: string
  hasTranscript: boolean
  hasSummary: boolean
}

export default function MeetingChatBot({ meetingId, hasTranscript, hasSummary }: MeetingChatBotProps) {
  const [messages, setMessages] = useState<Message[]>([])
  const [inputMessage, setInputMessage] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const handleSendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return

    if (!hasTranscript) {
      toast.error('Please transcribe the meeting first before using the chatbot')
      return
    }

    const userMessage = inputMessage.trim()
    setInputMessage('')
    
    // Add user message to chat
    const newUserMessage: Message = { role: 'user', content: userMessage }
    setMessages(prev => [...prev, newUserMessage])
    setIsLoading(true)

    try {
      // Build conversation history (excluding system messages)
      // Don't include the current message - it will be added by the backend
      const conversationHistory = messages.map(msg => ({
        role: msg.role,
        content: msg.content
      }))

      // Call API
      const response = await AIAPI.chatAboutMeeting(meetingId, userMessage, conversationHistory)

      if (response.success && response.response) {
        const assistantMessage: Message = { role: 'assistant', content: response.response }
        setMessages(prev => [...prev, assistantMessage])
      } else {
        throw new Error(response.error || 'Failed to get response')
      }
    } catch (error: any) {
      console.error('Failed to send message:', error)
      const errorMessage = error.response?.data?.detail || error.message || 'Failed to send message'
      toast.error(errorMessage)
      
      // Remove the user message if there was an error
      setMessages(prev => prev.slice(0, -1))
    } finally {
      setIsLoading(false)
      inputRef.current?.focus()
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  if (!hasTranscript) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center">
            <MessageCircle className="h-5 w-5 mr-2" />
            Meeting Chatbot
          </CardTitle>
          <CardDescription>
            Ask questions about this meeting
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col items-center justify-center py-12 text-center">
            <AlertCircle className="h-12 w-12 text-gray-400 mb-4" />
            <p className="text-gray-500 mb-2">Transcript required</p>
            <p className="text-sm text-gray-400">
              Please transcribe the meeting first to use the chatbot
            </p>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card className="flex flex-col h-[600px]">
      <CardHeader className="flex-shrink-0">
        <CardTitle className="flex items-center">
          <MessageCircle className="h-5 w-5 mr-2" />
          Meeting Chatbot
        </CardTitle>
        <CardDescription>
          Ask questions about this meeting. The AI has access to the transcript{hasSummary ? ' and summary' : ''}.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col flex-1 min-h-0 p-0">
        {/* Messages Area */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full text-center py-12">
              <MessageCircle className="h-12 w-12 text-gray-300 mb-4" />
              <p className="text-gray-500 mb-2">Start a conversation</p>
              <p className="text-sm text-gray-400 max-w-md">
                Ask questions about the meeting, such as:
              </p>
              <div className="mt-4 space-y-2 text-sm text-gray-400">
                <p>• "What were the main topics discussed?"</p>
                <p>• "What decisions were made?"</p>
                <p>• "What are the action items?"</p>
                <p>• "Who said what about [topic]?"</p>
              </div>
            </div>
          ) : (
            <>
              {messages.map((message, index) => (
                <div
                  key={index}
                  className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`max-w-[80%] rounded-lg px-4 py-2 ${
                      message.role === 'user'
                        ? 'bg-blue-500 text-white'
                        : 'bg-gray-100 text-gray-900'
                    }`}
                  >
                    <p className="text-sm whitespace-pre-wrap">{message.content}</p>
                  </div>
                </div>
              ))}
              {isLoading && (
                <div className="flex justify-start">
                  <div className="bg-gray-100 rounded-lg px-4 py-2">
                    <Loader2 className="h-4 w-4 animate-spin text-gray-500" />
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </>
          )}
        </div>

        {/* Input Area */}
        <div className="flex-shrink-0 border-t p-4">
          <div className="flex space-x-2">
            <input
              ref={inputRef}
              type="text"
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Ask a question about this meeting..."
              className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              disabled={isLoading}
            />
            <Button
              onClick={handleSendMessage}
              disabled={isLoading || !inputMessage.trim()}
              className="px-6"
            >
              {isLoading ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Send className="h-4 w-4" />
              )}
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}


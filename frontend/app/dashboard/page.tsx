'use client'

import { useEffect, useState } from 'react'
import { useAuth } from '@/lib/auth-context'
import { Navbar } from '@/components/navbar'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Calendar, Users, FileText, Clock, TrendingUp, Plus } from 'lucide-react'
import { useRouter } from 'next/navigation'
import { MeetingsAPI } from '@/lib/api'
import ZoomConnection from '@/components/ZoomConnection'
import toast from 'react-hot-toast'

interface DashboardStats {
  totalMeetings: number
  upcomingMeetings: number
  completedMeetings: number
  totalParticipants: number
  recentMeetings: any[]
}

export default function DashboardPage() {
  const { user, loading } = useAuth()
  const router = useRouter()
  const [stats, setStats] = useState<DashboardStats>({
    totalMeetings: 0,
    upcomingMeetings: 0,
    completedMeetings: 0,
    totalParticipants: 0,
    recentMeetings: []
  })
  const [loadingStats, setLoadingStats] = useState(true)

  useEffect(() => {
    if (!loading && !user) {
      router.push('/login')
    }
  }, [user, loading, router])

  useEffect(() => {
    if (user) {
      fetchDashboardStats()
    }
  }, [user])

  const fetchDashboardStats = async () => {
    try {
      setLoadingStats(true)
      
      // Fetch meetings
      const meetingsResponse = await MeetingsAPI.getMeetings({ limit: 10 })
      const meetings = meetingsResponse.meetings || []
      
      // Calculate stats
      const now = new Date()
      const upcomingMeetings = meetings.filter((meeting: any) => 
        new Date(meeting.start_time) > now && meeting.status === 'scheduled'
      ).length
      
      const completedMeetings = meetings.filter((meeting: any) => 
        meeting.status === 'completed'
      ).length

      // Calculate total participants
      const totalParticipants = meetings.reduce((sum: number, meeting: any) => 
        sum + (meeting.participant_count || 0), 0
      )

      setStats({
        totalMeetings: meetings.length,
        upcomingMeetings,
        completedMeetings,
        totalParticipants,
        recentMeetings: meetings.slice(0, 5)
      })
    } catch (error) {
      console.error('Failed to fetch dashboard stats:', error)
      toast.error('Failed to load dashboard data')
    } finally {
      setLoadingStats(false)
    }
  }

  if (loading || loadingStats) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="animate-pulse">
            <div className="h-8 bg-gray-200 rounded w-1/4 mb-6"></div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
              {[...Array(4)].map((_, i) => (
                <div key={i} className="h-32 bg-gray-200 rounded-lg"></div>
              ))}
            </div>
            <div className="h-64 bg-gray-200 rounded-lg"></div>
          </div>
        </div>
      </div>
    )
  }

  if (!user) {
    return null
  }

  const roleLabel =
    user.role === 'admin'
      ? 'Admin overview'
      : user.role === 'organizer'
      ? 'Organizer overview'
      : 'Customer overview'

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
            <p className="text-gray-600">
              Welcome back, {user.name}!{' '}
              <span className="text-gray-400">({roleLabel})</span>
            </p>
          </div>
          <Button onClick={() => router.push('/meetings?action=create')}>
            <Plus className="h-4 w-4 mr-2" />
            New Meeting
          </Button>
        </div>

        {/* Stats Grid (role-aware emphasis) */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          {/* Meetings card – always visible */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Total Meetings</CardTitle>
              <Calendar className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.totalMeetings}</div>
              <p className="text-xs text-muted-foreground">
                {user.role === 'organizer' ? 'Meetings you organized' : 'All time meetings'}
              </p>
            </CardContent>
          </Card>

          {/* Upcoming – more important for organizers */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Upcoming</CardTitle>
              <Clock className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.upcomingMeetings}</div>
              <p className="text-xs text-muted-foreground">
                {user.role === 'organizer' ? 'Your upcoming meetings' : 'Scheduled meetings'}
              </p>
            </CardContent>
          </Card>

          {/* Completed */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Completed</CardTitle>
              <TrendingUp className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.completedMeetings}</div>
              <p className="text-xs text-muted-foreground">Finished meetings</p>
            </CardContent>
          </Card>

          {/* Participants / usage */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Participants</CardTitle>
              <Users className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stats.totalParticipants}</div>
              <p className="text-xs text-muted-foreground">
                {user.role === 'customer'
                  ? 'Total attendees across your organization'
                  : 'Total attendees in your meetings'}
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Recent Meetings */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card>
            <CardHeader>
              <CardTitle>Recent Meetings</CardTitle>
              <CardDescription>
                Your latest meeting activity
              </CardDescription>
            </CardHeader>
            <CardContent>
              {stats.recentMeetings.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  <Calendar className="h-12 w-12 mx-auto mb-4 text-gray-300" />
                  <p>No meetings yet</p>
                  <Button 
                    className="mt-4" 
                    onClick={() => router.push('/meetings?action=create')}
                  >
                    Create your first meeting
                  </Button>
                </div>
              ) : (
                <div className="space-y-4">
                  {stats.recentMeetings.map((meeting) => (
                    <div 
                      key={meeting.id}
                      className="flex items-center justify-between p-4 border rounded-lg hover:bg-gray-50 cursor-pointer"
                      onClick={() => router.push(`/meetings/${meeting.id}`)}
                    >
                      <div>
                        <h4 className="font-medium">{meeting.title}</h4>
                        <p className="text-sm text-gray-500">
                          {new Date(meeting.start_time).toLocaleDateString()} at{' '}
                          {new Date(meeting.start_time).toLocaleTimeString()}
                        </p>
                      </div>
                      <div className="flex items-center space-x-2">
                        <span className={`px-2 py-1 text-xs rounded-full ${
                          meeting.status === 'completed' 
                            ? 'bg-green-100 text-green-800'
                            : meeting.status === 'scheduled'
                            ? 'bg-blue-100 text-blue-800'
                            : 'bg-gray-100 text-gray-800'
                        }`}>
                          {meeting.status}
                        </span>
                        <FileText className="h-4 w-4 text-gray-400" />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Quick Actions</CardTitle>
              <CardDescription>
                Common tasks and shortcuts
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                <Button 
                  className="w-full justify-start" 
                  variant="outline"
                  onClick={() => router.push('/meetings?action=create')}
                >
                  <Plus className="h-4 w-4 mr-2" />
                  Schedule New Meeting
                </Button>
                <Button 
                  className="w-full justify-start" 
                  variant="outline"
                  onClick={() => router.push('/reports')}
                >
                  <FileText className="h-4 w-4 mr-2" />
                  Generate Report
                </Button>
                <Button 
                  className="w-full justify-start" 
                  variant="outline"
                  onClick={() => router.push('/meetings')}
                >
                  <Calendar className="h-4 w-4 mr-2" />
                  View All Meetings
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Zoom Integration - Only for Organizers and Admins */}
        {(user?.role === 'organizer' || user?.role === 'admin') && (
          <div className="mt-6">
            <ZoomConnection userRole={user.role} />
          </div>
        )}
      </div>
    </div>
  )
}

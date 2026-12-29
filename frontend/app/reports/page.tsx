'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { useAuth } from '@/lib/auth-context'
import { Navbar } from '@/components/navbar'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Modal } from '@/components/ui/modal'
import { FileText, Download, Calendar, Filter, BarChart3, TrendingUp } from 'lucide-react'
import { format } from 'date-fns'
import { ReportsAPI, MeetingsAPI } from '@/lib/api'
import toast from 'react-hot-toast'

interface Report {
  report_id: string
  format: 'pdf' | 'csv'
  generated_at: string
  total_meetings: number
  download_url: string
}

export default function ReportsPage() {
  const { user, loading } = useAuth()
  const router = useRouter()
  const [reports, setReports] = useState<Report[]>([])
  const [loadingReports, setLoadingReports] = useState(true)
  const [showGenerateModal, setShowGenerateModal] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [filters, setFilters] = useState({
    from: '',
    to: '',
    format: 'pdf' as 'pdf' | 'csv'
  })

  useEffect(() => {
    if (!loading && !user) {
      router.push('/login')
    }
  }, [user, loading, router])

  useEffect(() => {
    if (user) {
      fetchReports()
    }
  }, [user])

  const fetchReports = async () => {
    try {
      setLoadingReports(true)
      const response = await ReportsAPI.getReports()
      setReports(response.reports || [])
    } catch (error) {
      console.error('Failed to fetch reports:', error)
      toast.error('Failed to load reports')
    } finally {
      setLoadingReports(false)
    }
  }

  const handleGenerateReport = async () => {
    try {
      setGenerating(true)
      const response = await ReportsAPI.generateReport('meeting_summary', {
        from: filters.from,
        to: filters.to,
        format: filters.format
      })
      
      if (response.success) {
        toast.success('Report generated successfully!')
        setShowGenerateModal(false)
        
        // Refresh the reports list from the backend
        fetchReports()
      }
    } catch (error) {
      console.error('Failed to generate report:', error)
      toast.error('Failed to generate report')
    } finally {
      setGenerating(false)
    }
  }

  const handleDownloadReport = async (report: any) => {
    try {
      setGenerating(true)
      
      // Use the download URL from the backend
      if (report.download_url) {
        const response = await fetch(`http://localhost:8000${report.download_url}`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          }
        })
        
        if (response.ok) {
          const blob = await response.blob()
          const url = window.URL.createObjectURL(blob)
          const link = document.createElement('a')
          link.href = url
          link.download = `${report.title}.${report.format}`
          document.body.appendChild(link)
          link.click()
          document.body.removeChild(link)
          window.URL.revokeObjectURL(url)
          
          toast.success('Report downloaded successfully!')
        } else {
          throw new Error('Failed to download report')
        }
      } else {
        // Fallback to regenerating the report
        const response = await ReportsAPI.generateReport(report.report_type, {
          from: report.filters?.from || '',
          to: report.filters?.to || '',
          format: report.format
        })
        
        if (response.success) {
          toast.success('Report downloaded successfully!')
        }
      }
    } catch (error) {
      console.error('Failed to download report:', error)
      toast.error('Failed to download report')
    } finally {
      setGenerating(false)
    }
  }

  if (loading || loadingReports) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="animate-pulse">
            <div className="h-8 bg-gray-200 rounded w-1/4 mb-6"></div>
            <div className="space-y-4">
              {[...Array(3)].map((_, i) => (
                <div key={i} className="h-24 bg-gray-200 rounded-lg"></div>
              ))}
            </div>
          </div>
        </div>
      </div>
    )
  }

  if (!user) {
    return null
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Reports</h1>
            <p className="text-gray-600">Generate and download meeting reports</p>
          </div>
          <Button onClick={() => setShowGenerateModal(true)}>
            <FileText className="h-4 w-4 mr-2" />
            Generate Report
          </Button>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Total Reports</CardTitle>
              <FileText className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{reports.length}</div>
              <p className="text-xs text-muted-foreground">
                Generated reports
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">This Month</CardTitle>
              <Calendar className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {reports.filter(report => {
                  const reportDate = new Date(report.generated_at)
                  const now = new Date()
                  return reportDate.getMonth() === now.getMonth() && 
                         reportDate.getFullYear() === now.getFullYear()
                }).length}
              </div>
              <p className="text-xs text-muted-foreground">
                Reports generated
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Most Popular</CardTitle>
              <TrendingUp className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {(() => {
                  if (reports.length === 0) return 'PDF'
                  const formatCounts = reports.reduce((acc, report) => {
                    acc[report.format] = (acc[report.format] || 0) + 1
                    return acc
                  }, {} as Record<string, number>)
                  const mostPopular = Object.entries(formatCounts).sort(([,a], [,b]) => b - a)[0]?.[0]?.toUpperCase()
                  return mostPopular || 'PDF'
                })()}
              </div>
              <p className="text-xs text-muted-foreground">
                Format preference
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Reports List */}
        {reports.length === 0 ? (
          <Card>
            <CardContent className="text-center py-12">
              <FileText className="h-12 w-12 mx-auto mb-4 text-gray-300" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">No reports yet</h3>
              <p className="text-gray-500 mb-4">
                Generate your first report to get insights from your meetings
              </p>
              <Button onClick={() => setShowGenerateModal(true)}>
                <FileText className="h-4 w-4 mr-2" />
                Generate Report
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {reports.map((report) => (
              <Card key={report.report_id} className="hover:shadow-md transition-shadow">
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-4">
                      <div className="w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center">
                        <FileText className="h-6 w-6 text-primary-600" />
                      </div>
                      <div>
                        <h3 className="text-lg font-semibold text-gray-900">
                          {report.title}
                        </h3>
                        <p className="text-sm text-gray-500">
                          Generated on {format(new Date(report.generated_at), 'MMM dd, yyyy h:mm a')}
                        </p>
                        <div className="flex items-center space-x-4 mt-1">
                          <span className="text-sm text-gray-600">
                            {report.report_type.replace('_', ' ').toUpperCase()}
                          </span>
                          <span className="text-sm text-gray-600">
                            {report.format.toUpperCase()} format
                          </span>
                          {report.file_size_bytes && (
                            <span className="text-sm text-gray-600">
                              {(report.file_size_bytes / 1024).toFixed(1)} KB
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center space-x-3">
                      <Button
                        variant="outline"
                        onClick={() => handleDownloadReport(report)}
                        disabled={generating}
                      >
                        <Download className="h-4 w-4 mr-2" />
                        {generating ? 'Generating...' : 'Download'}
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}

        {/* Generate Report Modal */}
        <Modal
          isOpen={showGenerateModal}
          onClose={() => setShowGenerateModal(false)}
          title="Generate Report"
          size="md"
        >
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">From Date</label>
                <Input
                  type="date"
                  value={filters.from}
                  onChange={(e) => setFilters(prev => ({ ...prev, from: e.target.value }))}
                />
              </div>
              <div>
                <label className="label">To Date</label>
                <Input
                  type="date"
                  value={filters.to}
                  onChange={(e) => setFilters(prev => ({ ...prev, to: e.target.value }))}
                />
              </div>
            </div>

            <div>
              <label className="label">Format</label>
              <select
                value={filters.format}
                onChange={(e) => setFilters(prev => ({ ...prev, format: e.target.value as 'pdf' | 'csv' }))}
                className="input"
              >
                <option value="pdf">PDF</option>
                <option value="csv">CSV</option>
              </select>
            </div>

            <div className="bg-blue-50 p-4 rounded-lg">
              <h4 className="font-medium text-blue-900 mb-2">Report Contents</h4>
              <ul className="text-sm text-blue-800 space-y-1">
                <li>• Meeting summaries and key points</li>
                <li>• Action items and assignments</li>
                <li>• Participant attendance</li>
                <li>• Meeting duration and statistics</li>
                <li>• Tags and categorization</li>
              </ul>
            </div>

            <div className="flex justify-end space-x-3 pt-4">
              <Button 
                variant="outline" 
                onClick={() => setShowGenerateModal(false)}
              >
                Cancel
              </Button>
              <Button 
                onClick={handleGenerateReport}
                disabled={generating || !filters.from || !filters.to}
              >
                {generating ? 'Generating...' : 'Generate Report'}
              </Button>
            </div>
          </div>
        </Modal>
      </div>
    </div>
  )
}

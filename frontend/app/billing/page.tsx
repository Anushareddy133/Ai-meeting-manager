'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { useAuth } from '@/lib/auth-context'
import { Navbar } from '@/components/navbar'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { 
  CreditCard, 
  Download, 
  Calendar, 
  TrendingUp, 
  DollarSign, 
  FileText,
  Clock,
  Users,
  Mic,
  Video
} from 'lucide-react'
import { format } from 'date-fns'
import { BillingAPI } from '@/lib/api'
import CheckoutButton from '@/components/CheckoutButton'
import PaymentForm from '@/components/PaymentForm'
import toast from 'react-hot-toast'

interface BillingInfo {
  current_plan: string
  monthly_usage: {
    meetings: number
    transcription_minutes: number
    storage_gb: number
  }
  limits: {
    meetings: number
    transcription_minutes: number
    storage_gb: number
  }
  next_billing_date: string
  amount_due: number
}

interface Invoice {
  id: string
  amount: number
  status: 'paid' | 'pending' | 'overdue'
  due_date: string
  created_at: string
  download_url?: string
}

interface UsageStats {
  total_meetings: number
  total_transcription_minutes: number
  total_storage_gb: number
  ai_processing_hours: number
  file_uploads: number
}

export default function BillingPage() {
  const { user, loading } = useAuth()
  const router = useRouter()
  const [billingInfo, setBillingInfo] = useState<BillingInfo | null>(null)
  const [invoices, setInvoices] = useState<Invoice[]>([])
  const [usageStats, setUsageStats] = useState<UsageStats | null>(null)
  const [loadingData, setLoadingData] = useState(true)
  const [showPaymentForm, setShowPaymentForm] = useState<string | null>(null)

  useEffect(() => {
    if (!loading && !user) {
      router.push('/login')
    }
  }, [user, loading, router])

  useEffect(() => {
    if (user) {
      fetchBillingData()
    }
  }, [user])

  const fetchBillingData = async () => {
    try {
      setLoadingData(true)
      const [billing, invoicesData, usage] = await Promise.all([
        BillingAPI.getBillingInfo(),
        BillingAPI.getInvoices(),
        BillingAPI.getUsageStats()
      ])
      
      setBillingInfo(billing)
      setInvoices(invoicesData.invoices || [])
      setUsageStats(usage)
    } catch (error) {
      console.error('Failed to fetch billing data:', error)
      toast.error('Failed to load billing information')
    } finally {
      setLoadingData(false)
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'paid':
        return 'bg-green-100 text-green-800'
      case 'pending':
        return 'bg-yellow-100 text-yellow-800'
      case 'overdue':
        return 'bg-red-100 text-red-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  const getUsagePercentage = (current: number, limit: number) => {
    return Math.min((current / limit) * 100, 100)
  }

  if (loading || loadingData) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="animate-pulse">
            <div className="h-8 bg-gray-200 rounded w-1/4 mb-6"></div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
              {[...Array(3)].map((_, i) => (
                <div key={i} className="h-32 bg-gray-200 rounded-lg"></div>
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
            <h1 className="text-3xl font-bold text-gray-900">Billing & Usage</h1>
            <p className="text-gray-600">Manage your subscription and view usage statistics</p>
          </div>
          <Button onClick={() => window.open('/billing/upgrade', '_blank')}>
            <CreditCard className="h-4 w-4 mr-2" />
            Upgrade Plan
          </Button>
        </div>

        {/* Testing Notice */}
        <Card className="mb-8 border-yellow-200 bg-yellow-50">
          <CardContent className="pt-6">
            <div className="flex items-start space-x-3">
              <div className="flex-shrink-0">
                <svg className="h-5 w-5 text-yellow-600" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
                </svg>
              </div>
              <div className="flex-1">
                <h3 className="text-sm font-semibold text-yellow-800 mb-1">Testing Mode</h3>
                <p className="text-sm text-yellow-700">
                  Billing functionality is fully implemented but currently turned off for proper testing purposes. 
                  All billing features are available in the codebase but disabled to allow testing without actual charges.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Current Plan & Billing Info */}
        {billingInfo && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center">
                  <CreditCard className="h-5 w-5 mr-2" />
                  Current Plan
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div>
                    <h3 className="text-2xl font-bold text-gray-900">{billingInfo.current_plan}</h3>
                    <p className="text-gray-600">Monthly subscription</p>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">Next billing date:</span>
                    <span className="font-medium">
                      {format(new Date(billingInfo.next_billing_date), 'MMM dd, yyyy')}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">Amount due:</span>
                    <span className="text-lg font-bold text-green-600">
                      ${billingInfo.amount_due.toFixed(2)}
                    </span>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center">
                  <TrendingUp className="h-5 w-5 mr-2" />
                  Usage This Month
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div>
                    <div className="flex justify-between text-sm mb-1">
                      <span>Meetings</span>
                      <span>{billingInfo.monthly_usage.meetings} / {billingInfo.limits.meetings}</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div 
                        className="bg-blue-600 h-2 rounded-full"
                        style={{ width: `${getUsagePercentage(billingInfo.monthly_usage.meetings, billingInfo.limits.meetings)}%` }}
                      ></div>
                    </div>
                  </div>
                  
                  <div>
                    <div className="flex justify-between text-sm mb-1">
                      <span>Transcription</span>
                      <span>{billingInfo.monthly_usage.transcription_minutes} / {billingInfo.limits.transcription_minutes} min</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div 
                        className="bg-green-600 h-2 rounded-full"
                        style={{ width: `${getUsagePercentage(billingInfo.monthly_usage.transcription_minutes, billingInfo.limits.transcription_minutes)}%` }}
                      ></div>
                    </div>
                  </div>
                  
                  <div>
                    <div className="flex justify-between text-sm mb-1">
                      <span>Storage</span>
                      <span>{billingInfo.monthly_usage.storage_gb} / {billingInfo.limits.storage_gb} GB</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div 
                        className="bg-purple-600 h-2 rounded-full"
                        style={{ width: `${getUsagePercentage(billingInfo.monthly_usage.storage_gb, billingInfo.limits.storage_gb)}%` }}
                      ></div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        {/* Usage Statistics */}
        {usageStats && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total Meetings</CardTitle>
                <Calendar className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{usageStats.total_meetings}</div>
                <p className="text-xs text-muted-foreground">All time</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Transcription</CardTitle>
                <Mic className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{usageStats.total_transcription_minutes}</div>
                <p className="text-xs text-muted-foreground">Minutes processed</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Storage Used</CardTitle>
                <Video className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{usageStats.total_storage_gb}</div>
                <p className="text-xs text-muted-foreground">GB stored</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">AI Processing</CardTitle>
                <Clock className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{usageStats.ai_processing_hours}</div>
                <p className="text-xs text-muted-foreground">Hours processed</p>
              </CardContent>
            </Card>
          </div>
        )}

        {/* Recent Invoices */}
        <Card className="mb-8">
          <CardHeader>
            <CardTitle className="flex items-center">
              <FileText className="h-5 w-5 mr-2" />
              Recent Invoices
            </CardTitle>
            <CardDescription>
              Your billing history and downloadable invoices
            </CardDescription>
          </CardHeader>
          <CardContent>
            {invoices.length === 0 ? (
              <div className="text-center py-8">
                <FileText className="h-12 w-12 mx-auto mb-4 text-gray-300" />
                <p className="text-gray-500">No invoices yet</p>
              </div>
            ) : (
              <div className="space-y-4">
                {invoices.map((invoice) => (
                  <div key={invoice.id}>
                    <div className="flex items-center justify-between p-4 border rounded-lg">
                      <div className="flex items-center space-x-4">
                        <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                          <FileText className="h-5 w-5 text-primary-600" />
                        </div>
                        <div>
                          <h4 className="font-medium">Invoice #{invoice.id.slice(-8)}</h4>
                          <p className="text-sm text-gray-500">
                            Due: {format(new Date(invoice.due_date), 'MMM dd, yyyy')}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center space-x-4">
                        <div className="text-right">
                          <p className="font-medium">${invoice.amount.toFixed(2)}</p>
                          <Badge className={getStatusColor(invoice.status)}>
                            {invoice.status}
                          </Badge>
                        </div>
                        <div className="flex items-center space-x-2">
                          {invoice.status === 'pending' && (
                            <>
                              {showPaymentForm === invoice.id ? (
                                <Button
                                  variant="outline"
                                  size="sm"
                                  onClick={() => setShowPaymentForm(null)}
                                >
                                  Cancel
                                </Button>
                              ) : (
                                <>
                                  <CheckoutButton
                                    invoiceId={invoice.id}
                                    amount={invoice.amount}
                                    size="sm"
                                    onSuccess={() => {
                                      setShowPaymentForm(null)
                                      fetchBillingData()
                                    }}
                                  />
                                  <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={() => setShowPaymentForm(invoice.id)}
                                  >
                                    Pay Here
                                  </Button>
                                </>
                              )}
                            </>
                          )}
                          {invoice.download_url && (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => window.open(invoice.download_url, '_blank')}
                            >
                              <Download className="h-4 w-4 mr-2" />
                              Download
                            </Button>
                          )}
                        </div>
                      </div>
                    </div>
                    {showPaymentForm === invoice.id && invoice.status === 'pending' && (
                      <div className="mt-4 p-4 border rounded-lg bg-gray-50">
                        <PaymentForm
                          invoiceId={invoice.id}
                          amount={invoice.amount}
                          onSuccess={() => {
                            setShowPaymentForm(null)
                            fetchBillingData()
                            toast.success('Payment successful!')
                          }}
                          onCancel={() => setShowPaymentForm(null)}
                        />
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Billing Actions */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Card>
            <CardHeader>
              <CardTitle>Payment Method</CardTitle>
              <CardDescription>
                Manage your payment information
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex items-center space-x-3">
                  <CreditCard className="h-5 w-5 text-gray-400" />
                  <div>
                    <p className="font-medium">•••• •••• •••• 4242</p>
                    <p className="text-sm text-gray-500">Expires 12/25</p>
                  </div>
                </div>
                <Button variant="outline" className="w-full">
                  Update Payment Method
                </Button>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Billing Settings</CardTitle>
              <CardDescription>
                Configure your billing preferences
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                <Button variant="outline" className="w-full justify-start">
                  <Download className="h-4 w-4 mr-2" />
                  Download All Invoices
                </Button>
                <Button variant="outline" className="w-full justify-start">
                  <Calendar className="h-4 w-4 mr-2" />
                  Billing History
                </Button>
                <Button variant="outline" className="w-full justify-start">
                  <Users className="h-4 w-4 mr-2" />
                  Contact Support
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
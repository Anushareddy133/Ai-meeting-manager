'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useAuth } from '@/lib/auth-context'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Calendar, Users, FileText, BarChart3, Mic, Brain } from 'lucide-react'

export default function HomePage() {
  const { user, loading } = useAuth()
  const router = useRouter()

  useEffect(() => {
    if (!loading && user) {
      router.push('/dashboard')
    }
  }, [user, loading, router])

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  if (user) {
    return null // Will redirect to dashboard
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-primary-50 to-secondary-50">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <div className="flex items-center">
              <Brain className="h-8 w-8 text-primary-600" />
              <span className="ml-2 text-2xl font-bold text-gray-900">AI Meeting Manager</span>
            </div>
            <div className="flex space-x-4">
              <Button 
                variant="outline" 
                onClick={() => router.push('/login')}
              >
                Sign In
              </Button>
              <Button 
                onClick={() => router.push('/register')}
              >
                Get Started
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
        <div className="text-center">
          <h1 className="text-4xl md:text-6xl font-bold text-gray-900 mb-6">
            Transform Your Meetings with
            <span className="text-primary-600"> AI Power</span>
          </h1>
          <p className="text-xl text-gray-600 mb-8 max-w-3xl mx-auto">
            Automatically transcribe, summarize, and extract actionable insights from your meetings. 
            Save time and never miss important details again.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Button 
              size="lg" 
              onClick={() => router.push('/register')}
              className="text-lg px-8 py-4"
            >
              Start Free Trial
            </Button>
            <Button 
              variant="outline" 
              size="lg"
              onClick={() => router.push('/login')}
              className="text-lg px-8 py-4"
            >
              Sign In
            </Button>
          </div>
        </div>

        {/* Features Grid */}
        <div className="mt-20 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          <Card>
            <CardHeader>
              <Mic className="h-12 w-12 text-primary-600 mb-4" />
              <CardTitle>Smart Transcription</CardTitle>
              <CardDescription>
                Automatically convert speech to text with 99%+ accuracy using advanced AI. Supports multiple languages and accents.
              </CardDescription>
            </CardHeader>
          </Card>

          <Card>
            <CardHeader>
              <FileText className="h-12 w-12 text-primary-600 mb-4" />
              <CardTitle>AI Summaries</CardTitle>
              <CardDescription>
                Get concise summaries and key takeaways from your meetings instantly. Never miss important decisions again.
              </CardDescription>
            </CardHeader>
          </Card>

          <Card>
            <CardHeader>
              <Users className="h-12 w-12 text-primary-600 mb-4" />
              <CardTitle>Action Items</CardTitle>
              <CardDescription>
                Automatically extract and track action items with assignees and due dates. Keep everyone accountable.
              </CardDescription>
            </CardHeader>
          </Card>

          <Card>
            <CardHeader>
              <Calendar className="h-12 w-12 text-primary-600 mb-4" />
              <CardTitle>Meeting Management</CardTitle>
              <CardDescription>
                Organize and manage all your meetings in one centralized platform. Schedule, record, and follow up seamlessly.
              </CardDescription>
            </CardHeader>
          </Card>

          <Card>
            <CardHeader>
              <BarChart3 className="h-12 w-12 text-primary-600 mb-4" />
              <CardTitle>Analytics & Reports</CardTitle>
              <CardDescription>
                Generate detailed reports and insights from your meeting data. Track productivity and engagement metrics.
              </CardDescription>
            </CardHeader>
          </Card>

          <Card>
            <CardHeader>
              <Brain className="h-12 w-12 text-primary-600 mb-4" />
              <CardTitle>Smart Search</CardTitle>
              <CardDescription>
                Find any information across all your meetings with semantic search. Ask questions in natural language.
              </CardDescription>
            </CardHeader>
          </Card>
        </div>

        {/* How It Works Section */}
        <div className="mt-32">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-4xl font-bold text-gray-900 mb-4">
              How It Works
            </h2>
            <p className="text-xl text-gray-600 max-w-3xl mx-auto">
              Transform your meetings in three simple steps
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div className="text-center">
              <div className="bg-primary-100 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-6">
                <span className="text-2xl font-bold text-primary-600">1</span>
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-4">Connect & Record</h3>
              <p className="text-gray-600">
                Connect your calendar and meeting platforms. Our AI automatically joins and records your meetings.
              </p>
            </div>

            <div className="text-center">
              <div className="bg-primary-100 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-6">
                <span className="text-2xl font-bold text-primary-600">2</span>
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-4">AI Processing</h3>
              <p className="text-gray-600">
                Our advanced AI transcribes, analyzes, and extracts key insights from your meeting content in real-time.
              </p>
            </div>

            <div className="text-center">
              <div className="bg-primary-100 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-6">
                <span className="text-2xl font-bold text-primary-600">3</span>
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-4">Get Insights</h3>
              <p className="text-gray-600">
                Receive instant summaries, action items, and detailed reports. Share insights with your team effortlessly.
              </p>
            </div>
          </div>
        </div>

        {/* Advanced Features Section */}
        <div className="mt-32 bg-gray-50 rounded-3xl p-12">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-4xl font-bold text-gray-900 mb-4">
              Advanced AI Features
            </h2>
            <p className="text-xl text-gray-600 max-w-3xl mx-auto">
              Powered by cutting-edge artificial intelligence to revolutionize your meeting experience
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-12">
            <div>
              <h3 className="text-2xl font-semibold text-gray-900 mb-6">Intelligent Analysis</h3>
              <ul className="space-y-4">
                <li className="flex items-start">
                  <div className="bg-primary-500 rounded-full w-2 h-2 mt-2 mr-3 flex-shrink-0"></div>
                  <span className="text-gray-600">Sentiment analysis to understand team dynamics</span>
                </li>
                <li className="flex items-start">
                  <div className="bg-primary-500 rounded-full w-2 h-2 mt-2 mr-3 flex-shrink-0"></div>
                  <span className="text-gray-600">Speaker identification and voice recognition</span>
                </li>
                <li className="flex items-start">
                  <div className="bg-primary-500 rounded-full w-2 h-2 mt-2 mr-3 flex-shrink-0"></div>
                  <span className="text-gray-600">Topic modeling and conversation flow analysis</span>
                </li>
                <li className="flex items-start">
                  <div className="bg-primary-500 rounded-full w-2 h-2 mt-2 mr-3 flex-shrink-0"></div>
                  <span className="text-gray-600">Automatic meeting categorization and tagging</span>
                </li>
              </ul>
            </div>

            <div>
              <h3 className="text-2xl font-semibold text-gray-900 mb-6">Smart Automation</h3>
              <ul className="space-y-4">
                <li className="flex items-start">
                  <div className="bg-primary-500 rounded-full w-2 h-2 mt-2 mr-3 flex-shrink-0"></div>
                  <span className="text-gray-600">Automatic follow-up email generation</span>
                </li>
                <li className="flex items-start">
                  <div className="bg-primary-500 rounded-full w-2 h-2 mt-2 mr-3 flex-shrink-0"></div>
                  <span className="text-gray-600">Calendar integration and scheduling assistance</span>
                </li>
                <li className="flex items-start">
                  <div className="bg-primary-500 rounded-full w-2 h-2 mt-2 mr-3 flex-shrink-0"></div>
                  <span className="text-gray-600">Real-time meeting quality scoring</span>
                </li>
                <li className="flex items-start">
                  <div className="bg-primary-500 rounded-full w-2 h-2 mt-2 mr-3 flex-shrink-0"></div>
                  <span className="text-gray-600">Intelligent reminder and notification system</span>
                </li>
              </ul>
            </div>
          </div>
        </div>

        {/* Pricing Section */}
        <div className="mt-32">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-4xl font-bold text-gray-900 mb-4">
              Simple, Transparent Pricing
            </h2>
            <p className="text-xl text-gray-600 max-w-3xl mx-auto">
              Choose the plan that fits your team's needs. No hidden fees, no surprises.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <Card className="border-2 border-gray-200">
              <CardHeader className="text-center">
                <h3 className="text-2xl font-bold text-gray-900">Starter</h3>
                <div className="mt-4">
                  <span className="text-4xl font-bold text-gray-900">$29</span>
                  <span className="text-gray-600">/month</span>
                </div>
                <p className="text-gray-600 mt-2">Perfect for small teams</p>
              </CardHeader>
              <CardContent className="space-y-4">
                <ul className="space-y-3">
                  <li className="flex items-center">
                    <div className="bg-green-500 rounded-full w-2 h-2 mr-3"></div>
                    <span className="text-gray-600">Up to 10 meetings/month</span>
                  </li>
                  <li className="flex items-center">
                    <div className="bg-green-500 rounded-full w-2 h-2 mr-3"></div>
                    <span className="text-gray-600">Basic transcription</span>
                  </li>
                  <li className="flex items-center">
                    <div className="bg-green-500 rounded-full w-2 h-2 mr-3"></div>
                    <span className="text-gray-600">AI summaries</span>
                  </li>
                  <li className="flex items-center">
                    <div className="bg-green-500 rounded-full w-2 h-2 mr-3"></div>
                    <span className="text-gray-600">Email support</span>
                  </li>
                </ul>
                <Button className="w-full mt-6" variant="outline">
                  Get Started
                </Button>
              </CardContent>
            </Card>

            <Card className="border-2 border-primary-500 relative">
              <div className="absolute -top-4 left-1/2 transform -translate-x-1/2">
                <span className="bg-primary-500 text-white px-4 py-1 rounded-full text-sm font-medium">
                  Most Popular
                </span>
              </div>
              <CardHeader className="text-center">
                <h3 className="text-2xl font-bold text-gray-900">Professional</h3>
                <div className="mt-4">
                  <span className="text-4xl font-bold text-gray-900">$79</span>
                  <span className="text-gray-600">/month</span>
                </div>
                <p className="text-gray-600 mt-2">Ideal for growing teams</p>
              </CardHeader>
              <CardContent className="space-y-4">
                <ul className="space-y-3">
                  <li className="flex items-center">
                    <div className="bg-green-500 rounded-full w-2 h-2 mr-3"></div>
                    <span className="text-gray-600">Up to 100 meetings/month</span>
                  </li>
                  <li className="flex items-center">
                    <div className="bg-green-500 rounded-full w-2 h-2 mr-3"></div>
                    <span className="text-gray-600">Advanced AI features</span>
                  </li>
                  <li className="flex items-center">
                    <div className="bg-green-500 rounded-full w-2 h-2 mr-3"></div>
                    <span className="text-gray-600">Action item tracking</span>
                  </li>
                  <li className="flex items-center">
                    <div className="bg-green-500 rounded-full w-2 h-2 mr-3"></div>
                    <span className="text-gray-600">Analytics dashboard</span>
                  </li>
                  <li className="flex items-center">
                    <div className="bg-green-500 rounded-full w-2 h-2 mr-3"></div>
                    <span className="text-gray-600">Priority support</span>
                  </li>
                </ul>
                <Button className="w-full mt-6">
                  Get Started
                </Button>
              </CardContent>
            </Card>

            <Card className="border-2 border-gray-200">
              <CardHeader className="text-center">
                <h3 className="text-2xl font-bold text-gray-900">Enterprise</h3>
                <div className="mt-4">
                  <span className="text-4xl font-bold text-gray-900">$199</span>
                  <span className="text-gray-600">/month</span>
                </div>
                <p className="text-gray-600 mt-2">For large organizations</p>
              </CardHeader>
              <CardContent className="space-y-4">
                <ul className="space-y-3">
                  <li className="flex items-center">
                    <div className="bg-green-500 rounded-full w-2 h-2 mr-3"></div>
                    <span className="text-gray-600">Unlimited meetings</span>
                  </li>
                  <li className="flex items-center">
                    <div className="bg-green-500 rounded-full w-2 h-2 mr-3"></div>
                    <span className="text-gray-600">Custom AI models</span>
                  </li>
                  <li className="flex items-center">
                    <div className="bg-green-500 rounded-full w-2 h-2 mr-3"></div>
                    <span className="text-gray-600">Advanced integrations</span>
                  </li>
                  <li className="flex items-center">
                    <div className="bg-green-500 rounded-full w-2 h-2 mr-3"></div>
                    <span className="text-gray-600">Dedicated support</span>
                  </li>
                  <li className="flex items-center">
                    <div className="bg-green-500 rounded-full w-2 h-2 mr-3"></div>
                    <span className="text-gray-600">Custom reporting</span>
                  </li>
                </ul>
                <Button className="w-full mt-6" variant="outline">
                  Contact Sales
                </Button>
              </CardContent>
            </Card>
          </div>
        </div>

        {/* Testimonials Section */}
        <div className="mt-32">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-4xl font-bold text-gray-900 mb-4">
              Trusted by Teams Worldwide
            </h2>
            <p className="text-xl text-gray-600 max-w-3xl mx-auto">
              See what our customers are saying about AI Meeting Manager
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <Card>
              <CardContent className="pt-6">
                <div className="flex items-center mb-4">
                  <div className="flex text-yellow-400">
                    {[...Array(5)].map((_, i) => (
                      <svg key={i} className="w-5 h-5 fill-current" viewBox="0 0 20 20">
                        <path d="M10 15l-5.878 3.09 1.123-6.545L.489 6.91l6.572-.955L10 0l2.939 5.955 6.572.955-4.756 4.635 1.123 6.545z"/>
                      </svg>
                    ))}
                  </div>
                </div>
                <p className="text-gray-600 mb-4">
                  "AI Meeting Manager has transformed how we conduct meetings. The automatic transcription and action item extraction saves us hours every week."
                </p>
                <div className="flex items-center">
                  <div className="w-10 h-10 bg-primary-100 rounded-full flex items-center justify-center mr-3">
                    <span className="text-primary-600 font-semibold">SM</span>
                  </div>
                  <div>
                    <p className="font-semibold text-gray-900">Sarah Mitchell</p>
                    <p className="text-sm text-gray-600">Product Manager, TechCorp</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="pt-6">
                <div className="flex items-center mb-4">
                  <div className="flex text-yellow-400">
                    {[...Array(5)].map((_, i) => (
                      <svg key={i} className="w-5 h-5 fill-current" viewBox="0 0 20 20">
                        <path d="M10 15l-5.878 3.09 1.123-6.545L.489 6.91l6.572-.955L10 0l2.939 5.955 6.572.955-4.756 4.635 1.123 6.545z"/>
                      </svg>
                    ))}
                  </div>
                </div>
                <p className="text-gray-600 mb-4">
                  "The AI summaries are incredibly accurate and help us stay focused on what matters most. Our meeting productivity has increased by 40%."
                </p>
                <div className="flex items-center">
                  <div className="w-10 h-10 bg-primary-100 rounded-full flex items-center justify-center mr-3">
                    <span className="text-primary-600 font-semibold">DJ</span>
                  </div>
                  <div>
                    <p className="font-semibold text-gray-900">David Johnson</p>
                    <p className="text-sm text-gray-600">CEO, StartupXYZ</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="pt-6">
                <div className="flex items-center mb-4">
                  <div className="flex text-yellow-400">
                    {[...Array(5)].map((_, i) => (
                      <svg key={i} className="w-5 h-5 fill-current" viewBox="0 0 20 20">
                        <path d="M10 15l-5.878 3.09 1.123-6.545L.489 6.91l6.572-.955L10 0l2.939 5.955 6.572.955-4.756 4.635 1.123 6.545z"/>
                      </svg>
                    ))}
                  </div>
                </div>
                <p className="text-gray-600 mb-4">
                  "The analytics dashboard gives us incredible insights into our team's communication patterns. It's like having a meeting consultant built-in."
                </p>
                <div className="flex items-center">
                  <div className="w-10 h-10 bg-primary-100 rounded-full flex items-center justify-center mr-3">
                    <span className="text-primary-600 font-semibold">AL</span>
                  </div>
                  <div>
                    <p className="font-semibold text-gray-900">Alex Lee</p>
                    <p className="text-sm text-gray-600">Operations Director, GlobalCorp</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>

        {/* CTA Section */}
        <div className="mt-32 bg-primary-600 rounded-3xl p-12 text-center">
          <h2 className="text-3xl md:text-4xl font-bold text-white mb-6">
            Ready to Transform Your Meetings?
          </h2>
          <p className="text-xl text-primary-100 mb-8 max-w-2xl mx-auto">
            Join thousands of teams who are already using AI Meeting Manager to make their meetings more productive and efficient.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Button 
              size="lg" 
              onClick={() => router.push('/register')}
              className="text-lg px-8 py-4 bg-white text-primary-600 hover:bg-gray-100"
            >
              Start Free Trial
            </Button>
            <Button 
              variant="outline" 
              size="lg"
              onClick={() => router.push('/login')}
              className="text-lg px-8 py-4 border-white text-white hover:bg-white hover:text-primary-600"
            >
              Schedule Demo
            </Button>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="bg-white border-t mt-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="text-center text-gray-600">
            <p>&copy; 2024 AI Meeting Manager. All rights reserved.</p>
          </div>
        </div>
      </footer>
    </div>
  )
}

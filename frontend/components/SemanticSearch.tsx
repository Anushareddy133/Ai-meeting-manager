'use client'

import { useState } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { Search, Clock, User, Tag, FileText, Mic, Video } from 'lucide-react'
import { format } from 'date-fns'
import { AIAPI } from '@/lib/api'
import toast from 'react-hot-toast'

interface SearchResult {
  meeting_id: string
  title: string
  content: string
  relevance_score: number
  meeting_date: string
  participants: string[]
  tags: string[]
  content_type: 'transcript' | 'summary' | 'action_items'
}

interface SemanticSearchProps {
  onResultClick?: (meetingId: string) => void
}

export default function SemanticSearch({ onResultClick }: SemanticSearchProps) {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<SearchResult[]>([])
  const [loading, setLoading] = useState(false)
  const [searchHistory, setSearchHistory] = useState<string[]>([])

  const handleSearch = async () => {
    if (!query.trim()) return

    try {
      setLoading(true)
      const response = await AIAPI.semanticSearch(query)
      setResults(response.results || [])
      
      // Add to search history
      if (!searchHistory.includes(query)) {
        setSearchHistory(prev => [query, ...prev.slice(0, 4)])
      }
    } catch (error) {
      console.error('Search failed:', error)
      toast.error('Search failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleSearch()
    }
  }

  const getContentIcon = (type: string) => {
    switch (type) {
      case 'transcript':
        return <Mic className="h-4 w-4" />
      case 'summary':
        return <FileText className="h-4 w-4" />
      case 'action_items':
        return <Tag className="h-4 w-4" />
      default:
        return <FileText className="h-4 w-4" />
    }
  }

  const getContentColor = (type: string) => {
    switch (type) {
      case 'transcript':
        return 'bg-blue-100 text-blue-800'
      case 'summary':
        return 'bg-green-100 text-green-800'
      case 'action_items':
        return 'bg-purple-100 text-purple-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  return (
    <div className="space-y-6">
      {/* Search Input */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center">
            <Search className="h-5 w-5 mr-2" />
            Semantic Search
          </CardTitle>
          <CardDescription>
            Search through meeting content using natural language
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div className="flex space-x-2">
              <Input
                placeholder="Search for meetings, topics, or specific content..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyPress={handleKeyPress}
                className="flex-1"
              />
              <Button onClick={handleSearch} disabled={loading || !query.trim()}>
                {loading ? 'Searching...' : 'Search'}
              </Button>
            </div>

            {/* Search History */}
            {searchHistory.length > 0 && (
              <div>
                <p className="text-sm font-medium text-gray-700 mb-2">Recent searches:</p>
                <div className="flex flex-wrap gap-2">
                  {searchHistory.map((term, index) => (
                    <Button
                      key={index}
                      variant="outline"
                      size="sm"
                      onClick={() => setQuery(term)}
                      className="text-xs"
                    >
                      {term}
                    </Button>
                  ))}
                </div>
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Search Results */}
      {results.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Search Results</CardTitle>
            <CardDescription>
              Found {results.length} result{results.length !== 1 ? 's' : ''} for "{query}"
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {results.map((result, index) => (
                <div
                  key={index}
                  className="p-4 border rounded-lg hover:shadow-md transition-shadow cursor-pointer"
                  onClick={() => onResultClick?.(result.meeting_id)}
                >
                  <div className="flex items-start justify-between mb-2">
                    <div className="flex-1">
                      <h3 className="font-semibold text-gray-900 mb-1">
                        {result.title}
                      </h3>
                      <div className="flex items-center space-x-4 text-sm text-gray-500 mb-2">
                        <div className="flex items-center">
                          <Clock className="h-4 w-4 mr-1" />
                          {format(new Date(result.meeting_date), 'MMM dd, yyyy')}
                        </div>
                        <div className="flex items-center">
                          <User className="h-4 w-4 mr-1" />
                          {result.participants.length} participants
                        </div>
                        <div className="flex items-center">
                          <div className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getContentColor(result.content_type)}`}>
                            {getContentIcon(result.content_type)}
                            <span className="ml-1 capitalize">{result.content_type.replace('_', ' ')}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                    <div className="text-right">
                      <Badge variant="outline" className="text-xs">
                        {Math.round(result.relevance_score * 100)}% match
                      </Badge>
                    </div>
                  </div>

                  <p className="text-gray-700 text-sm mb-3 line-clamp-2">
                    {result.content}
                  </p>

                  {result.tags.length > 0 && (
                    <div className="flex flex-wrap gap-1">
                      {result.tags.map((tag, tagIndex) => (
                        <Badge key={tagIndex} variant="secondary" className="text-xs">
                          {tag}
                        </Badge>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* No Results */}
      {query && results.length === 0 && !loading && (
        <Card>
          <CardContent className="text-center py-8">
            <Search className="h-12 w-12 mx-auto mb-4 text-gray-300" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No results found</h3>
            <p className="text-gray-500">
              Try different keywords or check your spelling
            </p>
          </CardContent>
        </Card>
      )}

      {/* Search Tips */}
      {!query && (
        <Card>
          <CardHeader>
            <CardTitle>Search Tips</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
              <div>
                <h4 className="font-medium mb-2">Search by content:</h4>
                <ul className="space-y-1 text-gray-600">
                  <li>• "action items about budget"</li>
                  <li>• "decisions made in Q4"</li>
                  <li>• "discussion about marketing"</li>
                </ul>
              </div>
              <div>
                <h4 className="font-medium mb-2">Search by participants:</h4>
                <ul className="space-y-1 text-gray-600">
                  <li>• "meetings with John Smith"</li>
                  <li>• "client presentations"</li>
                  <li>• "team standups"</li>
                </ul>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}

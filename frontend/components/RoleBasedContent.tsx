'use client'

import { useAuth } from '@/lib/auth-context'
import { ReactNode } from 'react'

interface RoleBasedContentProps {
  customer?: ReactNode
  organizer?: ReactNode
  admin?: ReactNode
  fallback?: ReactNode
}

export default function RoleBasedContent({ 
  customer, 
  organizer, 
  admin, 
  fallback 
}: RoleBasedContentProps) {
  const { user } = useAuth()

  if (!user) {
    return <>{fallback}</>
  }

  switch (user.role) {
    case 'customer':
      return <>{customer || fallback}</>
    case 'organizer':
      return <>{organizer || fallback}</>
    case 'admin':
      return <>{admin || fallback}</>
    default:
      return <>{fallback}</>
  }
}

// Hook for role-based rendering
export function useRoleBasedContent() {
  const { user } = useAuth()

  const isCustomer = user?.role === 'customer'
  const isOrganizer = user?.role === 'organizer'
  const isAdmin = user?.role === 'admin'
  const isOrganizerOrAdmin = isOrganizer || isAdmin
  const isAdminOnly = isAdmin

  return {
    isCustomer,
    isOrganizer,
    isAdmin,
    isOrganizerOrAdmin,
    isAdminOnly,
    userRole: user?.role
  }
}

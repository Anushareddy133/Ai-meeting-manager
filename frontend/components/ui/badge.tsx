import React from 'react'
import { clsx } from 'clsx'

interface BadgeProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: 'default' | 'secondary' | 'outline' | 'destructive'
  children: React.ReactNode
}

export function Badge({ variant = 'default', className, children, ...props }: BadgeProps) {
  return (
    <div
      className={clsx(
        'inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium',
        {
          'bg-primary-100 text-primary-800': variant === 'default',
          'bg-secondary-100 text-secondary-800': variant === 'secondary',
          'border border-secondary-200 text-secondary-800': variant === 'outline',
          'bg-red-100 text-red-800': variant === 'destructive',
        },
        className
      )}
      {...props}
    >
      {children}
    </div>
  )
}

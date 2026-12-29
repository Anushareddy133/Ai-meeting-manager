'use client'

import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { CreditCard, Loader2, ExternalLink } from 'lucide-react'
import { BillingAPI } from '@/lib/api'
import toast from 'react-hot-toast'

interface CheckoutButtonProps {
  invoiceId: string
  amount: number
  onSuccess?: () => void
  variant?: 'default' | 'outline' | 'ghost'
  size?: 'default' | 'sm' | 'lg'
  className?: string
}

export default function CheckoutButton({
  invoiceId,
  amount,
  onSuccess,
  variant = 'default',
  size = 'default',
  className = ''
}: CheckoutButtonProps) {
  const [loading, setLoading] = useState(false)

  const handleCheckout = async () => {
    try {
      setLoading(true)
      const response = await BillingAPI.createCheckoutSession(invoiceId)
      
      if (response.success && response.url) {
        // Redirect to Stripe Checkout
        window.location.href = response.url
      } else {
        throw new Error(response.error || 'Failed to create checkout session')
      }
    } catch (error: any) {
      console.error('Checkout error:', error)
      toast.error(error.message || 'Failed to start checkout')
    } finally {
      setLoading(false)
    }
  }

  return (
    <Button
      onClick={handleCheckout}
      disabled={loading}
      variant={variant}
      size={size}
      className={className}
    >
      {loading ? (
        <>
          <Loader2 className="h-4 w-4 mr-2 animate-spin" />
          Loading...
        </>
      ) : (
        <>
          <CreditCard className="h-4 w-4 mr-2" />
          Pay ${amount.toFixed(2)}
        </>
      )}
    </Button>
  )
}


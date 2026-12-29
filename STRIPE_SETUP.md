# Stripe Payment Integration Setup

## Overview
Full Stripe payment integration has been implemented for the AI Meeting Manager platform. This allows users to pay invoices directly through the application using Stripe Checkout or embedded payment forms.

## Features Implemented

### Backend
1. **Stripe Service** (`backend/app/services/stripe_service.py`)
   - Payment Intent creation
   - Checkout Session creation
   - Webhook handling for payment events
   - Refund processing (admin only)

2. **Payment Routes** (`backend/app/routes/billing.py`)
   - `POST /api/billing/payment/create-intent/{invoice_id}` - Create payment intent for embedded form
   - `POST /api/billing/payment/checkout/{invoice_id}` - Create Stripe Checkout session
   - `POST /api/billing/payment/webhook` - Handle Stripe webhook events
   - `POST /api/billing/payment/refund/{invoice_id}` - Process refunds (admin only)

### Frontend
1. **Payment Components**
   - `PaymentForm.tsx` - Embedded Stripe payment form using Stripe Elements
   - `CheckoutButton.tsx` - Button to redirect to Stripe Checkout

2. **Billing Page Updates**
   - Payment buttons for pending invoices
   - Inline payment form option
   - Checkout redirect option

## Environment Variables Required

### Backend (.env)
```bash
# Stripe Configuration
STRIPE_SECRET_KEY=sk_test_...  # Your Stripe secret key
STRIPE_WEBHOOK_SECRET=whsec_...  # Webhook signing secret from Stripe dashboard
FRONTEND_URL=http://localhost:3000  # Frontend URL for redirects
```

### Frontend (.env.local)
```bash
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_test_...  # Your Stripe publishable key
```

## Setup Steps

### 1. Create Stripe Account
1. Sign up at https://stripe.com
2. Get your API keys from the Dashboard → Developers → API keys
3. Copy the **Publishable key** and **Secret key**

### 2. Configure Webhooks
1. Go to Stripe Dashboard → Developers → Webhooks
2. Click "Add endpoint"
3. Set endpoint URL: `https://your-backend.com/api/billing/payment/webhook`
4. Select events to listen for:
   - `payment_intent.succeeded`
   - `payment_intent.payment_failed`
   - `checkout.session.completed`
5. Copy the **Signing secret** (starts with `whsec_`)

### 3. Install Dependencies

**Backend:**
```bash
cd backend
pip install -r requirements.txt
```

**Frontend:**
```bash
cd frontend
npm install
```

### 4. Set Environment Variables

Add the environment variables listed above to your `.env` files.

### 5. Test the Integration

1. **Test Mode**: Use Stripe test cards:
   - Success: `4242 4242 4242 4242`
   - Decline: `4000 0000 0000 0002`
   - Use any future expiry date and any CVC

2. **Test Flow**:
   - Create an invoice (or use existing pending invoice)
   - Go to Billing page
   - Click "Pay" on a pending invoice
   - Use test card to complete payment
   - Verify invoice status updates to "paid"

## Payment Methods

### Method 1: Stripe Checkout (Recommended)
- User clicks "Pay" button
- Redirects to Stripe-hosted checkout page
- After payment, redirects back to billing page
- Webhook updates invoice status automatically

### Method 2: Embedded Payment Form
- User clicks "Pay Here" button
- Inline payment form appears
- User enters card details directly on the page
- Payment processes without leaving the site

## Webhook Security

The webhook endpoint verifies the Stripe signature to ensure requests are from Stripe. Make sure to:
1. Set `STRIPE_WEBHOOK_SECRET` in your backend environment
2. Use HTTPS in production
3. Test webhooks using Stripe CLI or Dashboard

## Testing with Stripe CLI

```bash
# Install Stripe CLI
brew install stripe/stripe-cli/stripe

# Login
stripe login

# Forward webhooks to local server
stripe listen --forward-to localhost:8000/api/billing/payment/webhook
```

## Production Checklist

- [ ] Switch to live Stripe keys (replace `sk_test_` with `sk_live_`)
- [ ] Update webhook endpoint URL in Stripe Dashboard
- [ ] Set `FRONTEND_URL` to production URL
- [ ] Test payment flow end-to-end
- [ ] Set up monitoring for failed payments
- [ ] Configure email notifications for payments
- [ ] Review Stripe Dashboard for security settings

## Notes

- Payment intents are created on-demand when user initiates payment
- Invoice status is updated via webhook after successful payment
- Refunds require admin access and payment_intent_id stored with invoice
- For MVP, payment methods are not saved (one-time payments only)


# Services Marketplace & Job Board Implementation Guide

This document provides a comprehensive overview of the Services Marketplace (Gigs) and Job Board features implemented in Suqsphere.

## Table of Contents

1. [Database Models](#database-models)
2. [API Endpoints](#api-endpoints)
3. [Flutterwave Escrow Integration](#flutterwave-escrow-integration)
4. [Policy & Safety Features](#policy--safety-features)
5. [Frontend Integration Guide](#frontend-integration-guide)

---

## Database Models

### Services Marketplace (Gigs)

#### ServiceCategory
- **Purpose**: Categories for services/gigs (e.g., Web Development, Design, Writing)
- **Fields**: `name`, `description`, `icon`, `created_at`

#### Gig
- **Purpose**: Service request/gig posted by clients
- **Key Fields**:
  - `title`, `description`, `category`, `required_skills`
  - `client` (ForeignKey to User)
  - `budget`, `currency`, `deadline`
  - `status` (open, in_progress, completed, cancelled)
  - `selected_freelancer`, `selected_application`
  - `escrow_amount`, `escrow_transaction_ref`, `escrow_status`

#### GigApplication
- **Purpose**: Application submitted by freelancers for gigs
- **Key Fields**:
  - `gig`, `freelancer`
  - `proposal_message`, `proposed_price`, `estimated_delivery_time`
  - `status` (pending, accepted, rejected, withdrawn)
  - `policy_accepted`, `policy_accepted_at`

### Job Board

#### JobCategory
- **Purpose**: Categories for job listings
- **Fields**: `name`, `description`, `created_at`

#### JobListing
- **Purpose**: Job posting by employers
- **Key Fields**:
  - `job_title`, `company_name`, `job_type`, `location`, `category`
  - `description`, `requirements`
  - `salary_min`, `salary_max`, `salary_currency`, `salary_type`
  - `employer` (ForeignKey to User)
  - `is_active`, `is_closed`, `closed_at`

#### JobApplication
- **Purpose**: Application submitted by users for jobs
- **Key Fields**:
  - `job`, `applicant`
  - `cover_letter`, `resume`, `use_profile_as_resume`
  - `status` (pending, reviewing, shortlisted, rejected, withdrawn)
  - `policy_accepted`, `policy_accepted_at`

### Policy & Safety

#### PlatformPolicyAcceptance
- **Purpose**: Track user acceptance of platform policies
- **Key Fields**:
  - `user`, `policy_type` (gig_application, gig_acceptance, job_application, general)
  - `related_gig`, `related_job`
  - `accepted_at`, `ip_address`, `user_agent`, `warning_message_shown`

#### FraudReport
- **Purpose**: Report attempts to move communication/payments outside platform
- **Key Fields**:
  - `reporter`, `reported_user`
  - `related_gig`, `related_job`
  - `report_type`, `description`, `evidence`
  - `status` (pending, investigating, resolved, dismissed)

### Escrow

#### EscrowTransaction
- **Purpose**: Track escrow payments for gigs
- **Key Fields**:
  - `gig`, `client`, `freelancer`
  - `amount`, `currency`
  - `flutterwave_tx_ref`, `flutterwave_transaction_id`
  - `status` (pending, held, released_to_freelancer, refunded_to_client, failed)
  - `released_at`, `refunded_at`, `release_reason`

---

## API Endpoints

### Services Marketplace (Gigs)

#### Service Categories
- `GET /api/service-categories/` - List all service categories

#### Gigs
- `GET /api/gigs/` - List all gigs (with filters: status, category, client, search)
- `POST /api/gigs/create/` - Create a new gig
- `GET /api/gigs/my-gigs/` - Get gigs posted by current user
- `GET /api/gigs/<id>/` - Get gig details
- `PUT /api/gigs/<id>/` - Update gig (client only)
- `DELETE /api/gigs/<id>/` - Delete gig (client only)
- `POST /api/gigs/<id>/complete/` - Mark gig as completed (client only)

#### Gig Applications
- `GET /api/gig-applications/?gig_id=<id>` - List applications for a gig (client only)
- `GET /api/gig-applications/?my_applications=true` - List user's applications
- `POST /api/gig-applications/create/` - Apply for a gig (requires policy acceptance)
- `POST /api/gig-applications/<id>/accept/` - Accept application (client only, requires policy acceptance)
- `POST /api/gig-applications/<id>/reject/` - Reject application (client only)

### Job Board

#### Job Categories
- `GET /api/job-categories/` - List all job categories

#### Job Listings
- `GET /api/jobs/` - List all active jobs (with filters: category, job_type, location, employer, search)
- `POST /api/jobs/create/` - Create a new job listing
- `GET /api/jobs/my-jobs/` - Get job listings posted by current user
- `GET /api/jobs/<id>/` - Get job listing details
- `PUT /api/jobs/<id>/` - Update job listing (employer only)
- `DELETE /api/jobs/<id>/` - Delete job listing (employer only)
- `POST /api/jobs/<id>/close/` - Close job listing (employer only)

#### Job Applications
- `GET /api/job-applications/?job_id=<id>` - List applications for a job (employer only)
- `GET /api/job-applications/?my_applications=true` - List user's applications
- `POST /api/job-applications/create/` - Apply for a job (requires policy acceptance)
- `POST /api/job-applications/<id>/update-status/` - Update application status (employer only)

### Platform Safety

- `GET /api/policy-warning/?policy_type=<type>` - Get platform policy warning message
- `GET /api/policy-acceptances/` - List user's policy acceptances
- `GET /api/fraud-reports/` - List fraud reports filed by user
- `POST /api/fraud-reports/create/` - Create a fraud report

### Escrow Payments

- `POST /api/escrow/initialize/<gig_id>/` - Initialize escrow payment (client only)
- `POST /api/escrow/verify/` - Verify escrow payment status
- `GET /api/escrow/<id>/` - Get escrow transaction details
- `POST /api/escrow/<id>/release/` - Release escrow to freelancer (client only)
- `POST /api/escrow/<id>/refund/` - Refund escrow to client

---

## Flutterwave Escrow Integration

### Configuration

Set the following in `settings.py`:
```python
FLW_SECRET_KEY = "YOUR_FLUTTERWAVE_SECRET_KEY"
FLW_PUBLIC_KEY = "YOUR_FLUTTERWAVE_PUBLIC_KEY"
FRONTEND_URL = "https://suqsphere.com"
```

### Escrow Flow

1. **Initialize Escrow Payment**
   - Client calls `/api/escrow/initialize/<gig_id>/`
   - System creates Flutterwave payment link
   - Escrow transaction record created with status 'pending'

2. **Payment Verification**
   - After payment, call `/api/escrow/verify/` with `tx_ref` or `transaction_id`
   - System verifies payment with Flutterwave API
   - If successful, escrow status changes to 'held'
   - Both client and freelancer receive notifications

3. **Release Escrow**
   - When gig is completed, client calls `/api/escrow/<id>/release/`
   - Escrow status changes to 'released_to_freelancer'
   - Freelancer receives notification
   - Funds should be transferred to freelancer (implementation depends on Flutterwave transfer API)

4. **Refund Escrow**
   - In case of disputes/cancellations, call `/api/escrow/<id>/refund/`
   - Escrow status changes to 'refunded_to_client'
   - Client receives notification
   - Funds should be refunded (implementation depends on Flutterwave refund API)

---

## Policy & Safety Features

### Policy Warning Message

The platform policy warning is displayed:
- Before submitting a gig application
- Before accepting a gig application
- Before submitting a job application
- Inside gig/job detail pages

**Warning Message:**
```
⚠️ IMPORTANT WARNING: Do not take this job or payment outside of Suqsphere. 
Suqsphere is not liable for disputes, fraud, or losses that occur outside the platform. 
All communication and payments must remain within the Suqsphere platform for your protection.
```

### Policy Acceptance Tracking

- Every policy acceptance is recorded in `PlatformPolicyAcceptance` model
- Includes: user, policy_type, related entity, timestamp, IP address, user agent
- Required before:
  - Applying for gigs
  - Accepting gig applications
  - Applying for jobs

### Fraud Reporting

Users can report:
- Off-platform payment requests
- Off-platform communication requests
- Suspicious behavior
- Scam/fraud
- Other violations

Reports are stored with:
- Reporter and reported user information
- Related gig/job
- Description and evidence
- Status tracking (pending, investigating, resolved, dismissed)

---

## Frontend Integration Guide

### Displaying Policy Warning

Before critical actions (apply, accept), show a modal or checkbox with the policy warning:

```javascript
// Fetch policy warning
const response = await fetch('/api/policy-warning/?policy_type=gig_application');
const data = await response.json();

// Display warning and require acceptance
if (!userAcceptedPolicy) {
    showModal(data.warning);
    // Require checkbox or explicit confirmation
}
```

### Creating a Gig

```javascript
const createGig = async (gigData) => {
    const response = await fetch('/api/gigs/create/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Token ${authToken}`
        },
        body: JSON.stringify(gigData)
    });
    return await response.json();
};
```

### Applying for a Gig

```javascript
const applyForGig = async (gigId, applicationData) => {
    // First, show policy warning and get acceptance
    if (!policyAccepted) {
        throw new Error('Policy must be accepted');
    }
    
    const response = await fetch('/api/gig-applications/create/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Token ${authToken}`
        },
        body: JSON.stringify({
            ...applicationData,
            gig: gigId,
            policy_accepted: true
        })
    });
    return await response.json();
};
```

### Escrow Payment Flow

```javascript
// 1. Initialize escrow
const initializeEscrow = async (gigId, amount) => {
    const response = await fetch(`/api/escrow/initialize/${gigId}/`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Token ${authToken}`
        },
        body: JSON.stringify({ amount })
    });
    const data = await response.json();
    
    // Redirect to Flutterwave payment page
    window.location.href = data.payment_link;
};

// 2. After payment, verify (on callback page)
const verifyPayment = async (txRef) => {
    const response = await fetch('/api/escrow/verify/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Token ${authToken}`
        },
        body: JSON.stringify({ tx_ref: txRef })
    });
    return await response.json();
};

// 3. Release escrow when gig completed
const releaseEscrow = async (escrowId) => {
    const response = await fetch(`/api/escrow/${escrowId}/release/`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Token ${authToken}`
        }
    });
    return await response.json();
};
```

---

## Important Notes

1. **Authentication**: All endpoints (except public listings) require authentication via token
2. **Authorization**: Users can only manage their own gigs/jobs/applications
3. **Policy Acceptance**: Mandatory before applying or accepting applications
4. **Escrow**: Only client can initialize and release escrow payments
5. **Notifications**: System automatically creates notifications for relevant events
6. **Database Indexes**: Properly indexed for performance on status, dates, and relationships

---

## Next Steps

1. Run migrations: `python manage.py migrate`
2. Create initial service/job categories via admin or fixtures
3. Integrate frontend UI for creating and viewing gigs/jobs
4. Implement Flutterwave payment callbacks
5. Set up admin interface for managing fraud reports
6. Add email notifications for important events
7. Implement escrow fund transfer/refund logic (requires Flutterwave Transfer API)


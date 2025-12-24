# Mobile App - Services Marketplace & Job Board

Complete React Native implementation for Services Marketplace (Gigs) and Job Board features.

## 📦 Installation

```bash
# Install required dependencies
npm install axios @expo/vector-icons @react-native-community/datetimepicker
npm install @react-native-picker/picker expo-document-picker
```

## 🚀 Quick Start

1. **Copy all files** from `mobile-app/` to your React Native project

2. **Update API configuration** in `config/api.js`:
   ```javascript
   export const API_BASE_URL = 'https://suqsphere.com/api';
   ```

3. **Add navigation routes** - See `NAVIGATION_EXAMPLE.js`

4. **Set up AuthContext** - Ensure your app has an AuthContext providing `token` and `user`

5. **Test the screens** - Navigate to `GigsList` or `JobsList`

## 📱 Features Implemented

### Services Marketplace
- ✅ Browse gigs with search and filters
- ✅ Create new gigs
- ✅ View gig details
- ✅ Apply for gigs with proposals
- ✅ Manage applications (accept/reject)
- ✅ Escrow payment system
- ✅ Policy warnings and acceptance

### Job Board
- ✅ Browse jobs with search and filters
- ✅ Create job listings
- ✅ View job details
- ✅ Apply with cover letter and resume
- ✅ Manage applications (shortlist/reject)
- ✅ Policy warnings and acceptance

### Safety Features
- ✅ Policy warning modal
- ✅ Fraud reporting system
- ✅ Mandatory policy acceptance

## 🎨 Brand Colors

All screens use your brand colors:
- Dark Green: `#354b32`
- Yellow: `#fee367`
- Brown: `#654321`

## 📚 Documentation

- **FRONTEND_INTEGRATION_GUIDE.md** - Complete integration guide
- **NAVIGATION_EXAMPLE.js** - Navigation setup examples
- **SERVICES_AND_JOBS_IMPLEMENTATION.md** - Backend API documentation

## ⚠️ Important Notes

1. Replace `useAuth()` hook with your actual auth context
2. Update `API_BASE_URL` with your backend URL
3. Test with real API endpoints
4. Handle network errors appropriately
5. Add proper error boundaries

## 🔧 Customization

All screens are fully customizable:
- Colors in constants at top of each file
- Styles in `StyleSheet.create()`
- Layout and component structure


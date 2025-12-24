# Frontend Integration Guide - Services Marketplace & Job Board

This guide explains how to integrate the Services Marketplace and Job Board features into your React Native mobile app.

## 📁 File Structure

```
mobile-app/
├── services/
│   ├── GigsListScreen.js          # Browse and filter gigs
│   ├── CreateGigScreen.js         # Create new gig
│   ├── GigDetailScreen.js         # View gig details and manage
│   ├── ApplyGigScreen.js          # Apply for a gig
│   ├── EscrowPaymentScreen.js     # Handle escrow payments
│   └── FraudReportScreen.js       # Report fraud/off-platform activity
├── jobs/
│   ├── JobsListScreen.js          # Browse and filter jobs
│   ├── CreateJobScreen.js         # Create new job listing
│   └── JobDetailScreen.js         # View job details and apply
├── components/
│   └── PolicyWarningModal.js      # Policy acceptance modal
├── config/
│   └── api.js                     # API configuration
└── utils/
    └── imageUtils.js              # Image utility functions
```

## 🚀 Installation Steps

### 1. Install Required Dependencies

```bash
npm install axios @expo/vector-icons @react-native-community/datetimepicker
npm install @react-native-picker/picker expo-document-picker
```

### 2. Update API Configuration

Edit `mobile-app/config/api.js`:

```javascript
export const API_BASE_URL = 'https://suqsphere.com/api';
// Or for local development:
// export const API_BASE_URL = 'http://your-ip:8000/api';
```

### 3. Set Up AuthContext

Make sure you have an AuthContext that provides `token` and `user`:

```javascript
// Example AuthContext structure
export const AuthContext = createContext({
  token: null,
  user: null,
  isAuthenticated: false,
  // ... other auth methods
});
```

### 4. Add Navigation Routes

Update your navigation setup (App.js or navigation file):

```javascript
import { createStackNavigator } from '@react-navigation/stack';
import GigsListScreen from './services/GigsListScreen';
import CreateGigScreen from './services/CreateGigScreen';
import GigDetailScreen from './services/GigDetailScreen';
import ApplyGigScreen from './services/ApplyGigScreen';
import EscrowPaymentScreen from './services/EscrowPaymentScreen';
import JobsListScreen from './jobs/JobsListScreen';
import CreateJobScreen from './jobs/CreateJobScreen';
import JobDetailScreen from './jobs/JobDetailScreen';
import FraudReportScreen from './services/FraudReportScreen';

const Stack = createStackNavigator();

// Services Marketplace Stack
<Stack.Screen name="GigsList" component={GigsListScreen} />
<Stack.Screen name="CreateGig" component={CreateGigScreen} />
<Stack.Screen name="GigDetail" component={GigDetailScreen} />
<Stack.Screen name="ApplyGig" component={ApplyGigScreen} />
<Stack.Screen name="EscrowPayment" component={EscrowPaymentScreen} />

// Job Board Stack
<Stack.Screen name="JobsList" component={JobsListScreen} />
<Stack.Screen name="CreateJob" component={CreateJobScreen} />
<Stack.Screen name="JobDetail" component={JobDetailScreen} />

// Safety
<Stack.Screen name="FraudReport" component={FraudReportScreen} />
```

### 5. Add Navigation Links

Add buttons to your main navigation/menu to access these features:

```javascript
// In your main menu/navigation
<TouchableOpacity onPress={() => navigation.navigate('GigsList')}>
  <Text>Services Marketplace</Text>
</TouchableOpacity>

<TouchableOpacity onPress={() => navigation.navigate('JobsList')}>
  <Text>Job Board</Text>
</TouchableOpacity>
```

## 📱 Screen Features

### Services Marketplace (Gigs)

#### GigsListScreen
- Browse all available gigs
- Search and filter by category
- Filter by status (open, in_progress, completed)
- Pull-to-refresh
- Navigate to gig details

#### CreateGigScreen
- Create new service request/gig
- Set budget, deadline, required skills
- Select category and currency

#### GigDetailScreen
- View full gig details
- Apply for gig (freelancers)
- View applications (clients)
- Accept/reject applications (clients)
- Mark gig as completed (clients)
- Initialize escrow payment
- Policy warning displayed

#### ApplyGigScreen
- Submit proposal with message, price, delivery time
- Mandatory policy acceptance
- Policy warning modal

#### EscrowPaymentScreen
- Initialize escrow payment via Flutterwave
- View escrow status
- Release escrow to freelancer (when gig completed)

### Job Board

#### JobsListScreen
- Browse all active job listings
- Search and filter by category
- Filter by job type (full-time, part-time, contract, etc.)
- Pull-to-refresh

#### CreateJobScreen
- Create new job listing
- Set job type, location, salary range
- Add description and requirements

#### JobDetailScreen
- View full job details
- Apply with cover letter and resume
- Upload resume or use profile as resume
- View applications (employers)
- Update application status (employers)
- Close job listing (employers)
- Policy warning displayed

### Safety Features

#### PolicyWarningModal
- Displayed before critical actions
- Required checkbox acceptance
- Cannot proceed without acceptance

#### FraudReportScreen
- Report off-platform payment attempts
- Report off-platform communication
- Report suspicious behavior
- Submit evidence

## 🔐 Policy Enforcement

The app enforces policy acceptance at multiple points:

1. **Before Applying for Gig** - PolicyWarningModal shown
2. **Before Accepting Application** - PolicyWarningModal shown
3. **Before Applying for Job** - PolicyWarningModal shown
4. **In Detail Screens** - Warning text displayed

Policy acceptance is tracked in the backend and stored with timestamps.

## 💳 Escrow Payment Flow

1. Client accepts freelancer application
2. Client navigates to EscrowPaymentScreen
3. Client enters amount and initiates payment
4. Flutterwave payment link opens
5. Client completes payment
6. Payment verified automatically (or manually)
7. Escrow status changes to "held"
8. When gig completed, client can release escrow
9. Funds released to freelancer

## 🎨 Brand Colors

The screens use your brand colors:
- `BRAND_DARK_GREEN = '#354b32'` - Primary background, buttons
- `BRAND_YELLOW = '#fee367'` - Accent text, icons
- `BRAND_BROWN = '#654321'` - Secondary text, prices

## 📝 Important Notes

### Required Props/Context

All screens expect:
- `navigation` prop (React Navigation)
- `route.params` for detail screens (contains `gigId` or `jobId`)
- `useAuth()` hook providing `token` and `user`

### API Authentication

All API calls require authentication token:
```javascript
headers: {
  Authorization: `Token ${token}`,
}
```

### File Uploads

Job applications support resume upload using `expo-document-picker`:
```javascript
import * as DocumentPicker from 'expo-document-picker';
```

### Date Picker

Gig creation uses `@react-native-community/datetimepicker`:
```javascript
import DateTimePicker from '@react-native-community/datetimepicker';
```

## 🐛 Troubleshooting

### Images not loading
- Check `ensureHttps` utility
- Verify image URLs from API
- Check CORS settings on backend

### API calls failing
- Verify `API_BASE_URL` is correct
- Check authentication token is valid
- Ensure backend is running and accessible

### Policy modal not showing
- Verify `PolicyWarningModal` is imported
- Check modal visibility state
- Ensure `onAccept` callback is provided

### Payment link not opening
- Check `Linking.canOpenURL` support
- Verify Flutterwave payment link format
- Test on real device (not simulator)

## 🔄 Next Steps

1. **Test all screens** with real API endpoints
2. **Style adjustments** to match your app's design
3. **Add error handling** for network failures
4. **Implement loading states** where needed
5. **Add success/error notifications** (toast messages)
6. **Test escrow payment flow** with Flutterwave sandbox
7. **Add navigation from main menu** to new features

## 📚 Additional Resources

- React Navigation: https://reactnavigation.org/
- Axios: https://axios-http.com/
- Expo Document Picker: https://docs.expo.dev/versions/latest/sdk/document-picker/
- DateTimePicker: https://github.com/react-native-datetimepicker/datetimepicker

---

**Status**: ✅ All screens created and ready for integration!


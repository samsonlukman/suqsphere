# Integration Instructions - Jobs & Gigs Features

## Step 1: Install Dependencies

Run this command in your React Native project root:

```bash
npm install @react-native-picker/picker expo-document-picker @react-native-community/datetimepicker
```

Or if using yarn:

```bash
yarn add @react-native-picker/picker expo-document-picker @react-native-community/datetimepicker
```

## Step 2: Add Top Navigation Icons

In your main navigation header/top bar component (where the Market icon is), add two new icons:

```javascript
// Find where your Market icon is defined and add these nearby:

<TouchableOpacity
  onPress={() => navigation.navigate('MyGigsHub')}
  style={styles.topNavIcon}
>
  <Ionicons name="briefcase" size={24} color={BRAND_YELLOW} />
</TouchableOpacity>

<TouchableOpacity
  onPress={() => navigation.navigate('MyJobsHub')}
  style={styles.topNavIcon}
>
  <Ionicons name="business" size={24} color={BRAND_YELLOW} />
</TouchableOpacity>
```

## Step 3: Add Navigation Routes

Add these routes to your navigation stack (likely in App.js or your navigation file):

```javascript
import MyGigsHubScreen from './services/MyGigsHubScreen';
import GigsListScreen from './services/GigsListScreen';
import CreateGigScreen from './services/CreateGigScreen';
import GigDetailScreen from './services/GigDetailScreen';
import ApplyGigScreen from './services/ApplyGigScreen';
import EscrowPaymentScreen from './services/EscrowPaymentScreen';

import MyJobsHubScreen from './jobs/MyJobsHubScreen';
import JobsListScreen from './jobs/JobsListScreen';
import CreateJobScreen from './jobs/CreateJobScreen';
import JobDetailScreen from './jobs/JobDetailScreen';

import FraudReportScreen from './services/FraudReportScreen';
import PolicyWarningModal from './components/PolicyWarningModal';

// In your Stack Navigator:

// Gigs Stack
<Stack.Screen name="MyGigsHub" component={MyGigsHubScreen} />
<Stack.Screen name="GigsList" component={GigsListScreen} />
<Stack.Screen name="CreateGig" component={CreateGigScreen} />
<Stack.Screen name="GigDetail" component={GigDetailScreen} />
<Stack.Screen name="ApplyGig" component={ApplyGigScreen} />
<Stack.Screen name="EscrowPayment" component={EscrowPaymentScreen} />

// Jobs Stack
<Stack.Screen name="MyJobsHub" component={MyJobsHubScreen} />
<Stack.Screen name="JobsList" component={JobsListScreen} />
<Stack.Screen name="CreateJob" component={CreateJobScreen} />
<Stack.Screen name="JobDetail" component={JobDetailScreen} />

// Safety
<Stack.Screen name="FraudReport" component={FraudReportScreen} />
```

## Step 4: Update API Configuration

Make sure `mobile-app/config/api.js` has your correct API URL:

```javascript
export const API_BASE_URL = 'https://suqsphere.com/api';
// Or for local development:
// export const API_BASE_URL = 'http://your-ip:8000/api';
```

## Step 5: Verify AuthContext

Ensure your `AuthContext` provides `token` and `user`:

```javascript
// Your AuthContext should provide:
const { token, user } = useAuth();
```

## Step 6: Test Integration

1. Navigate to MyGigsHub or MyJobsHub via the top navigation icons
2. Test creating a new gig/job
3. Test browsing and applying
4. Test the hub screens showing stats and recent items

## Architecture Overview

```
Top Navigation Bar
├── Social Media (existing)
├── Market (existing) 
│   └── MyMarketProfileScreen (hub)
│       ├── Active Listings
│       ├── My Orders
│       ├── My Sales
│       └── ...
├── Gigs (NEW) ← Add icon here
│   └── MyGigsHubScreen (hub)
│       ├── Posted Gigs
│       ├── In Progress
│       ├── Completed
│       └── My Applications
└── Jobs (NEW) ← Add icon here
    └── MyJobsHubScreen (hub)
        ├── Posted Jobs
        ├── Active
        ├── Closed
        └── My Applications
```

Each feature has autonomy with its own:
- Hub screen (main entry point)
- List screens (browse all items)
- Detail screens
- Create screens
- Management screens


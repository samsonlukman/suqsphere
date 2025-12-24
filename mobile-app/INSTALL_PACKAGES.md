# Package Installation Instructions

## Required Packages

Install these packages in your React Native project:

```bash
npm install @react-native-picker/picker expo-document-picker @react-native-community/datetimepicker
```

Or with yarn:

```bash
yarn add @react-native-picker/picker expo-document-picker @react-native-community/datetimepicker
```

## Package Details

### @react-native-picker/picker
- **Purpose**: Dropdown picker for selecting categories, currencies, job types, etc.
- **Used in**: CreateGigScreen, CreateJobScreen, FraudReportScreen
- **Docs**: https://github.com/react-native-picker/picker

### expo-document-picker
- **Purpose**: File picker for resume uploads in job applications
- **Used in**: JobDetailScreen (when applying for jobs)
- **Docs**: https://docs.expo.dev/versions/latest/sdk/document-picker/

### @react-native-community/datetimepicker
- **Purpose**: Date/time picker for gig deadlines
- **Used in**: CreateGigScreen
- **Docs**: https://github.com/react-native-datetimepicker/datetimepicker

## Already Required (Should already be installed)

These should already be in your project:
- `axios` - HTTP client for API calls
- `@expo/vector-icons` - Icon library (Ionicons)
- `react-native` - React Native core
- `react` - React core

## Installation Verification

After installation, verify by checking your `package.json`:

```json
{
  "dependencies": {
    "@react-native-picker/picker": "^2.x.x",
    "expo-document-picker": "^11.x.x",
    "@react-native-community/datetimepicker": "^7.x.x"
  }
}
```

## Platform-Specific Notes

### iOS
- Run `cd ios && pod install` after installing packages
- DateTimePicker works out of the box

### Android
- DateTimePicker requires Android 6.0+ (API 23+)
- DocumentPicker requires file access permissions (handled automatically by Expo)

## Troubleshooting

### If Picker doesn't show on Android
- Ensure you've run `npx react-native run-android` after installation
- Check AndroidManifest.xml for proper permissions

### If DocumentPicker fails
- Ensure you're using Expo SDK 40+
- Check that file permissions are granted

### If DateTimePicker doesn't work
- Ensure you're using a compatible React Native version (0.60+)
- For Expo, ensure you're using Expo SDK 40+


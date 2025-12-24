# Remaining Files to Update with VerifiedAvatar

This document tracks which files still need to be updated to use VerifiedAvatar component.

## Already Updated ✅
- Feed.js
- RandomPosts.js  
- PostDetail.js
- ProfileScreen.js (main profile pic)
- SearchResultsScreen.js
- CampaignDetailScreen.js (in crowdfunding)

## Still Need Updates

### 1. MessagesScreen.js
- Line ~305: Conversation avatar
- Line ~357: Friend avatar in messages

### 2. services/GigDetailScreen.js  
- Line ~205: Client profile picture

### 3. FriendsMarketScreen.js
- Line ~70: Seller profile picture

### 4. CreatePostScreen.js
- Line ~350: User profile in tag list

### 5. ProfileScreen.js
- Line ~875: Connection item profile pic (needs verification)

### 6. Other service/job screens
- services/MyGigsHubScreen.js
- services/GigsListScreen.js
- jobs/MyJobsHubScreen.js
- jobs/JobsListScreen.js
- jobs/JobDetailScreen.js
- And other service/job related screens

### 7. Crowdfunding screens (if not done)
- All avatar displays in crowdfunding screens

## Instructions for Each Update

For each file:
1. Add import: `import VerifiedAvatar from '../components/VerifiedAvatar';`
2. Replace `<Image source={...profile_pics...} style={...} />` with `<VerifiedAvatar user={userObject} size={size} />`
3. Remove unused Image imports if no longer needed
4. Remove unused style definitions for profile pics

## Pattern to Replace

**Before:**
```javascript
<Image 
  source={{ uri: `${API_BASE_URL}${user.profile_pics}` }} 
  style={styles.avatar} 
/>
```

**After:**
```javascript
<VerifiedAvatar user={user} size={40} />
```

Note: Make sure the `user` object includes the `verified` field from the API.





import axios from 'axios';
import { API_BASE_URL } from '../../config/api';

const apiPath = (path) => `${API_BASE_URL}/api${path}`;

export function createGigsApi(token) {
  const headers = token ? { Authorization: `Token ${token}` } : {};
  const authConfig = (extra = {}) => ({ headers: { ...headers, ...extra.headers }, ...extra });

  return {
    listExperts: (params = {}) =>
      axios.get(apiPath('/experts/'), { params, ...authConfig() }),

    getExpert: (userId) =>
      axios.get(apiPath(`/experts/${userId}/`), authConfig()),

    listSkills: () =>
      axios.get(apiPath('/artisan-skills/'), authConfig()),

    getArtisanProfile: (userId) =>
      axios.get(apiPath(userId ? `/artisan-profile/${userId}/` : '/artisan-profile/'), authConfig()),

    updateArtisanProfile: (data) =>
      axios.put(apiPath('/artisan-profile/'), data, authConfig()),

    getServiceProfile: (userId) =>
      axios.get(apiPath(userId ? `/service-profile/${userId}/` : '/service-profile/'), authConfig()),

    updateServiceProfile: (data) =>
      axios.put(apiPath('/service-profile/'), data, authConfig()),

    bookExpert: (data) =>
      axios.post(apiPath('/gigs/book/'), data, authConfig()),

    listMyGigs: (role = 'all') =>
      axios.get(apiPath('/gigs/my-gigs/'), { params: { role }, ...authConfig() }),

    getGig: (gigId) =>
      axios.get(apiPath(`/gigs/${gigId}/`), authConfig()),

    respondToGig: (gigId, action) =>
      axios.post(apiPath(`/gigs/${gigId}/respond/`), { action }, authConfig()),

    completeGig: (gigId) =>
      axios.post(apiPath(`/gigs/${gigId}/complete/`), {}, authConfig()),

    fundGig: (gigId) =>
      axios.post(apiPath(`/gigs/${gigId}/fund/`), {}, authConfig()),

    verifyGigFunding: (gigId, transactionId) =>
      axios.post(apiPath(`/gigs/${gigId}/fund/verify/`), { transaction_id: transactionId }, authConfig()),

    initializeEscrow: (gigId, amount) =>
      axios.post(apiPath(`/escrow/initialize/${gigId}/`), { amount }, authConfig()),

    releaseEscrow: (escrowId, reason) =>
      axios.post(apiPath(`/escrow/${escrowId}/release/`), { reason }, authConfig()),

    getGigConversation: (gigId, freelancerId) =>
      axios.get(apiPath(`/gigs/${gigId}/conversation/${freelancerId}/`), authConfig()),

    listGigApplications: (params) =>
      axios.get(apiPath('/gig-applications/'), { params, ...authConfig() }),

    getGigProfile: (userId) =>
      axios.get(apiPath(userId ? `/gig-profile/${userId}/` : '/gig-profile/'), authConfig()),

    getReviews: (userId) =>
      axios.get(apiPath(`/service-reviews/${userId}/`), authConfig()),

    createReview: (data) =>
      axios.post(apiPath('/service-reviews/create/'), data, authConfig()),

    getUser: () =>
      axios.get(apiPath('/user/'), authConfig()),

    updateProfile: (data) =>
      axios.put(apiPath('/profile/edit/'), data, authConfig()),

    uploadWorkPhoto: (formData) =>
      axios.post(apiPath('/artisan-work-photos/'), formData, authConfig({
        headers: { ...headers, 'Content-Type': 'multipart/form-data' },
      })),

    listWorkPhotos: () =>
      axios.get(apiPath('/artisan-work-photos/'), authConfig()),

    reportFraud: (data) =>
      axios.post(apiPath('/fraud-reports/create/'), data, authConfig()),
  };
}

export function useGigsApi(token) {
  return createGigsApi(token);
}

export function mediaUrl(path) {
  if (!path) return null;
  if (path.startsWith('http')) return path;
  return `${API_BASE_URL}${path.startsWith('/') ? path : `/${path}`}`;
}

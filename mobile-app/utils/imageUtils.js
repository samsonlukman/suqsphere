// Image utility functions

export const ensureHttps = (url) => {
  if (!url) return null;
  if (typeof url !== 'string') return null;
  if (url.startsWith('http://') || url.startsWith('https://')) {
    return url;
  }
  if (url.startsWith('//')) {
    return `https:${url}`;
  }
  if (url.startsWith('/')) {
    return `https://suqsphere.com${url}`;
  }
  return `https://suqsphere.com/${url}`;
};

export const getImageUri = (img) => {
  if (!img) return null;
  if (typeof img === 'string') {
    return ensureHttps(img);
  }
  if (img.image) {
    const imagePath = typeof img.image === 'string' ? img.image : img.image.url || img.image;
    if (!imagePath) return null;
    return ensureHttps(imagePath);
  }
  return null;
};


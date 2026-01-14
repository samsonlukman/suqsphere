# Nginx Configuration for Video Streaming

This document provides the nginx configuration needed for production-grade video streaming.

## Current Configuration

Your nginx config at `/etc/nginx/sites-available/suqsphere` should include the following for media files:

```nginx
# Media files with video streaming support
location /media/ {
    alias /home/ubuntu/suqsphere/media/;
    
    # Enable range requests for video seeking
    add_header Accept-Ranges bytes;
    
    # CORS headers for video streaming
    add_header Access-Control-Allow-Origin *;
    add_header Access-Control-Allow-Methods 'GET, HEAD, OPTIONS';
    add_header Access-Control-Allow-Headers 'Range, Content-Type, Accept';
    add_header Access-Control-Expose-Headers 'Content-Range, Content-Length, Accept-Ranges';
    
    # Cache media files
    expires 30d;
    add_header Cache-Control "public, max-age=2592000, immutable";
    
    # Handle OPTIONS requests for CORS preflight
    if ($request_method = 'OPTIONS') {
        add_header Access-Control-Allow-Origin *;
        add_header Access-Control-Allow-Methods 'GET, HEAD, OPTIONS';
        add_header Access-Control-Allow-Headers 'Range, Content-Type, Accept';
        add_header Access-Control-Max-Age 1728000;
        add_header Content-Type 'text/plain charset=UTF-8';
        add_header Content-Length 0;
        return 204;
    }
    
    # Enable range requests (critical for video seeking)
    proxy_set_header Range $http_range;
    proxy_set_header If-Range $http_if_range;
    
    # Disable buffering for better streaming
    proxy_buffering off;
    proxy_request_buffering off;
}
```

## Video-Specific Configuration

For better video performance, you can add specific handling for video files:

```nginx
# Video files with optimized streaming
location ~* /media/reels/videos/.*\.(mp4|webm|ogg)$ {
    alias /home/ubuntu/suqsphere/media/;
    
    # Enable range requests
    add_header Accept-Ranges bytes;
    
    # CORS headers
    add_header Access-Control-Allow-Origin *;
    add_header Access-Control-Allow-Methods 'GET, HEAD, OPTIONS';
    add_header Access-Control-Allow-Headers 'Range, Content-Type, Accept';
    add_header Access-Control-Expose-Headers 'Content-Range, Content-Length, Accept-Ranges';
    
    # Video-specific headers
    add_header Content-Type video/mp4;
    
    # Cache for 1 year (videos don't change)
    expires 1y;
    add_header Cache-Control "public, max-age=31536000, immutable";
    
    # Handle OPTIONS
    if ($request_method = 'OPTIONS') {
        add_header Access-Control-Allow-Origin *;
        add_header Access-Control-Allow-Methods 'GET, HEAD, OPTIONS';
        add_header Access-Control-Allow-Headers 'Range, Content-Type, Accept';
        add_header Access-Control-Max-Age 1728000;
        add_header Content-Type 'text/plain charset=UTF-8';
        add_header Content-Length 0;
        return 204;
    }
}
```

## Testing

After updating nginx config:

1. Test the configuration:
   ```bash
   sudo nginx -t
   ```

2. Reload nginx:
   ```bash
   sudo systemctl reload nginx
   ```

3. Test video streaming:
   ```bash
   curl -I -H "Range: bytes=0-1023" https://suqsphere.com/media/reels/videos/your-video.mp4
   ```
   
   You should see:
   - `HTTP/1.1 206 Partial Content` (for range requests)
   - `Content-Range: bytes 0-1023/...` header
   - `Accept-Ranges: bytes` header

## Troubleshooting

If videos still don't play:

1. Check nginx error logs:
   ```bash
   sudo tail -f /var/log/nginx/error.log
   ```

2. Verify file permissions:
   ```bash
   ls -la /home/ubuntu/suqsphere/media/reels/videos/
   ```
   Files should be readable by nginx (usually `www-data` user).

3. Test direct file access:
   ```bash
   curl -I https://suqsphere.com/media/reels/videos/your-video.mp4
   ```

4. Check CORS headers in browser console (F12 → Network tab)


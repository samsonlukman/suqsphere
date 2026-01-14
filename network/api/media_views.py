"""
Production-grade media file serving with proper headers for video streaming.
This view ensures videos work correctly with range requests, CORS, and proper content types.
"""
from django.http import FileResponse, Http404, HttpResponse
from django.conf import settings
from django.views.decorators.cache import cache_control
from django.views.decorators.http import condition
from django.utils.http import http_date
import os
import mimetypes


@cache_control(max_age=31536000, public=True)  # Cache for 1 year
def serve_media_file(request, file_path):
    """
    Serve media files with proper headers for video streaming.
    Supports HTTP range requests for video seeking.
    """
    # Security: prevent directory traversal
    if '..' in file_path or file_path.startswith('/'):
        raise Http404("Invalid file path")
    
    # Build full file path
    full_path = os.path.join(settings.MEDIA_ROOT, file_path)
    
    # Check if file exists
    if not os.path.exists(full_path) or not os.path.isfile(full_path):
        raise Http404("File not found")
    
    # Get file size
    file_size = os.path.getsize(full_path)
    
    # Get content type
    content_type, encoding = mimetypes.guess_type(full_path)
    if not content_type:
        content_type = 'application/octet-stream'
    
    # Handle range requests (for video seeking)
    range_header = request.META.get('HTTP_RANGE', '').strip()
    
    if range_header:
        # Parse range header
        range_match = range_header.replace('bytes=', '').split('-')
        start = int(range_match[0]) if range_match[0] else 0
        end = int(range_match[1]) if range_match[1] and range_match[1] else file_size - 1
        
        # Validate range
        if start >= file_size or end >= file_size or start > end:
            response = HttpResponse(status=416)  # Range Not Satisfiable
            response['Content-Range'] = f'bytes */{file_size}'
            return response
        
        # Open file and read the requested range
        with open(full_path, 'rb') as f:
            f.seek(start)
            content = f.read(end - start + 1)
        
        # Create partial content response
        response = HttpResponse(content, status=206, content_type=content_type)
        response['Content-Length'] = len(content)
        response['Content-Range'] = f'bytes {start}-{end}/{file_size}'
        response['Accept-Ranges'] = 'bytes'
        
    else:
        # Serve full file
        response = FileResponse(
            open(full_path, 'rb'),
            content_type=content_type
        )
        response['Content-Length'] = file_size
        response['Accept-Ranges'] = 'bytes'
    
    # Add CORS headers for video streaming
    response['Access-Control-Allow-Origin'] = '*'
    response['Access-Control-Allow-Methods'] = 'GET, HEAD, OPTIONS'
    response['Access-Control-Allow-Headers'] = 'Range, Content-Type, Accept'
    response['Access-Control-Expose-Headers'] = 'Content-Range, Content-Length, Accept-Ranges'
    
    # Cache headers
    response['Cache-Control'] = 'public, max-age=31536000, immutable'
    
    # Content type specific headers
    if content_type.startswith('video/'):
        response['Content-Type'] = content_type
        # Ensure videos are streamable
        response['X-Content-Type-Options'] = 'nosniff'
    
    return response


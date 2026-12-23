import os
import mimetypes
import logging
from urllib.parse import unquote
from .response import HttpResponse

# Files are served from here unless another folder is given
DEFAULT_ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public")


class RequestHandler:
    def __init__(self, document_root=DEFAULT_ROOT, routes=None):
        self.document_root = document_root
        self.routes = routes or {}  # Dictionary mapping paths to handler functions
        self.logger = logging.getLogger('request_handler')
        
        # Initialize mime types
        mimetypes.init()
        
    def handle_request(self, request):
        """Main entry point for handling an HTTP request"""
        try:
            # Log the request
            self.logger.info(f"{request.method} {request.path} {request.protocol}")
            
            # Check if we have a registered route handler
            if request.path in self.routes:
                return self.routes[request.path](request)
            
            # If no specific route, try to serve a file
            if request.method not in ("GET", "HEAD"):
                return HttpResponse(405).with_text("405 Method Not Allowed").with_header("Allow", "GET, HEAD")
            return self._serve_file(request)
        except Exception as e:
            self.logger.error(f"Error handling request: {e}")
            return HttpResponse(500).with_text("500 Internal Server Error")
                
    def _serve_file(self, request):
        """Serve a static file"""
        # Normalize path to prevent directory traversal attacks
        target_path = self._normalize_path(request.path)
        
        # Check if file exists
        if target_path is None or not os.path.isfile(target_path):
            return HttpResponse(404).with_text("404 Not Found")
        
        # Determine content type
        content_type, encoding = mimetypes.guess_type(target_path)
        if content_type is None or encoding:
            content_type = "application/octet-stream"
            
        with open(target_path, 'rb') as f:
            return HttpResponse(200).with_content(f.read(), content_type)
    
    def _normalize_path(self, path):
        """Convert URL path to file system path. Returns None for anything outside the document root."""
        # Remove the query string, then decode escapes such as %20.
        # Decoding comes before the checks, so an escaped ../ is caught too.
        path = unquote(path.split('?', 1)[0])
        if '\0' in path:
            return None
        if path.endswith('/'):
            path += 'index.html'  # Default document
        
        # realpath also follows symbolic links that point outside the root
        root_path = os.path.realpath(self.document_root)
        full_path = os.path.realpath(os.path.join(root_path, path.lstrip('/')))
        
        if os.path.commonpath([root_path, full_path]) != root_path:
            return None
        return full_path
    
    def register_route(self, path, handler_func):
        """Register a handler function for a specific path"""
        self.routes[path] = handler_func

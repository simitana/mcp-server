class McpError(Exception):
    def __init__(self, code, message, data=None, http_status=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data
        self.http_status = http_status

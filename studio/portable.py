"""Start the Windows desktop demo on loopback only."""
import mimetypes
import os
from http.server import ThreadingHTTPServer
from .jobs import windows_blender
from .server import Handler


def local_server():
    # Windows registry associations can override JS MIME types, breaking ES modules.
    mimetypes.add_type('text/javascript', '.js')
    mimetypes.add_type('text/css', '.css')
    mimetypes.add_type('text/html', '.html')
    try:
        return ThreadingHTTPServer(('127.0.0.1',8765),Handler)
    except OSError as exc:
        if getattr(exc,'winerror',None) not in (10048,10013):
            raise
        return ThreadingHTTPServer(('127.0.0.1',0),Handler)


def main():
    with local_server() as server:
        url=f'http://127.0.0.1:{server.server_port}/'
        print('Forma   ',url)
        print('Nie zamykaj tego okna podczas pracy. Zakończ przez Ctrl+C.')
        print('Renderowanie:', windows_blender() or 'tylko gotowe ujęcia. Do nowych zainstaluj Blender 5.3.',flush=True)
        try:
            os.startfile(url)
        except OSError:
            print('Skopiuj powyższy adres do przeglądarki.')
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=='__main__':
    main()

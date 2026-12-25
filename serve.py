"""로컬 서버 실행 스크립트.

index.html 을 더블클릭하면 ES 모듈이 CORS 정책에 막혀 3D가 뜨지 않는다.
이 스크립트로 띄우면 그 문제 없이 바로 열린다.

    python serve.py            # 8000 포트 (기본: 127.0.0.1 로컬 전용)
    python serve.py 8080       # 포트 지정
    python serve.py --lan      # LAN 외부 접속 허용 (0.0.0.0)
    python serve.py 8080 --host 0.0.0.0
"""

import argparse
import http
import http.server
import ipaddress
import os
import socket
import socketserver
import threading
import urllib.parse
import webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000


def _has_hidden_segment(raw_path: str) -> bool:
    path = urllib.parse.unquote(urllib.parse.urlsplit(raw_path).path, errors="surrogatepass")
    segments = [seg for seg in path.replace("\\", "/").split("/") if seg]
    return any(seg.startswith(".") for seg in segments)


def _is_loopback(host: str) -> bool:
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="돼지 저금통 공장 라인 3D 시뮬레이터 로컬 서버")
    parser.add_argument("port", nargs="?", type=int, default=DEFAULT_PORT, help="수신 포트 (기본: 8000)")
    parser.add_argument("--host", default=None, help=f"바인드 주소 (기본: {DEFAULT_HOST})")
    parser.add_argument("--lan", action="store_true", help="LAN 외부 접속 허용 (0.0.0.0 바인드)")
    args = parser.parse_args(argv)
    if args.host is not None:
        host = args.host
    elif args.lan:
        host = "0.0.0.0"
    else:
        host = DEFAULT_HOST
    return host, args.port


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def send_head(self):
        if _has_hidden_segment(self.path):
            self.send_error(http.HTTPStatus.FORBIDDEN, "Forbidden")
            return None
        return super().send_head()

    def end_headers(self):
        # 수정한 JS/CSS 가 캐시에 가려 안 보이는 일을 막는다
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        pass  # 요청 로그는 생략


def main(argv=None):
    host, port = parse_args(argv)
    socketserver.TCPServer.allow_reuse_address = True
    try:
        server = socketserver.TCPServer((host, port), Handler)
    except OSError as err:
        print(f"[오류] {port} 포트를 열 수 없습니다: {err}")
        print(f"       다른 포트로 실행해 보세요 —  python serve.py {port + 1}")
        return 1

    print("돼지 저금통 공장 라인 3D 시뮬레이터")
    if _is_loopback(host):
        url = f"http://localhost:{port}/" if host.lower() in ("127.0.0.1", "localhost") else f"http://{host}:{port}/"
        print(f"  로컬:   {url}")
    elif host == "0.0.0.0":
        url = f"http://localhost:{port}/"
        try:
            local_ip = socket.gethostbyname(socket.gethostname())
        except OSError:
            local_ip = host
        print(f"  로컬:   {url}")
        print(f"  외부:   http://{local_ip}:{port}/")
    else:
        url = f"http://{host}:{port}/"
        print(f"  외부:   {url}")
    print("  종료: Ctrl+C")
    threading.Timer(0.5, webbrowser.open, args=[url]).start()

    with server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\n서버를 종료했습니다.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Petit serveur local du jeu. Le navigateur vérifie chaque fichier : une mise à jour est visible dès la relance."""
import sys, os
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
class Jeu(SimpleHTTPRequestHandler):
    def end_headers(self): self.send_header('Cache-Control', 'no-cache'); super().end_headers()
    def log_message(self, *a): pass
os.chdir(os.path.dirname(os.path.abspath(__file__)))
ThreadingHTTPServer.allow_reuse_address = False  # un seul serveur à la fois
try: serveur = ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1]) if len(sys.argv) > 1 else 8421), Jeu)
except OSError: sys.exit('Le serveur du jeu tourne déjà.')
serveur.serve_forever()

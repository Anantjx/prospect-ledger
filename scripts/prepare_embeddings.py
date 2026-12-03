"""Explicit online preparation; the application itself only loads cached files."""
from sentence_transformers import SentenceTransformer

MODEL = 'sentence-transformers/all-MiniLM-L6-v2'
if __name__ == '__main__':
    print('Downloading/preparing', MODEL)
    SentenceTransformer(MODEL)
    model = SentenceTransformer(MODEL, local_files_only=True)
    vector = model.encode(['Meridian offline model preparation'])
    print('Local cache verified; dimensions:', len(vector[0]))

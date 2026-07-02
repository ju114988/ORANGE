from pathlib import Path
from PIL import Image
root = Path('D:/ORANGE')
img = Image.open(root / 'build' / 'orange-icon.png')
img.save(root / 'build' / 'orange.ico', format='ICO', sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
print((root / 'build' / 'orange.ico').stat().st_size)

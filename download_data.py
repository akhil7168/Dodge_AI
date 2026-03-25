import gdown
import os

url = 'https://drive.google.com/file/d/1UqaLbFaveV-3MEuiUrzKydhKmkeC1iAL/view?usp=sharing'
output = 'dataset.xlsx'
gdown.download(url, output, quiet=False, fuzzy=True)

print(f"Downloaded to {os.path.abspath(output)}")

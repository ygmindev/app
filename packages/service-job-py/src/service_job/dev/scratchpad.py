from img2table.document import Image
from img2table.ocr import TesseractOCR

ocr = TesseractOCR(n_threads=1, lang="eng")
doc = Image("/Users/yoongeemin/Documents/image.png")
extracted_tables = doc.extract_tables(
    ocr=ocr,
    # implicit_rows=True,
    # implicit_columns=True,
    borderless_tables=True,
)
for table in extracted_tables:
    print(table.df)
    print("\n")

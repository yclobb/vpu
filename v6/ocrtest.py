import sys, time, cv2
from looks import clips
from rapidocr_onnxruntime import RapidOCR
ocr = RapidOCR()
cap = cv2.VideoCapture(clips()['22-11'])
for t in [3.6, 4.0, 4.6, 5.2, 6.5]:
    cap.set(0, t*1000); ok, f = cap.read(); h, w = f.shape[:2]
    crop = f[int(.78*h):h, int(.80*w):int(.97*w)]
    t0 = time.time(); r, _ = ocr(crop)
    print(t, [(x[1], round(x[2], 2)) for x in (r or [])], f'{time.time()-t0:.2f}s')
    t0 = time.time(); r, _ = ocr(f); print('   full frame:', [x[1] for x in (r or [])][:12], f'{time.time()-t0:.2f}s')

import cv2

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Kamera tidak dapat dibuka.")
    exit()

print("Kamera berhasil dibuka.")
print("Tekan tombol Q pada jendela kamera untuk keluar.")

while True:
    ret, frame = cap.read()

    if not ret:
        print("Frame tidak dapat dibaca.")
        break

    cv2.imshow("Tes Kamera Bawaan Laptop", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
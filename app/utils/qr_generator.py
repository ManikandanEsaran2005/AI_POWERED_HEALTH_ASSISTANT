import os

try:
    import qrcode
    HAS_QRCODE = True
except ImportError:
    HAS_QRCODE = False

def generate_prescription_qr(prescription_id, output_dir):
    """
    Generates a QR code for a given prescription ID.
    Points to the pharmacy prescription verification endpoint.
    Saves image under output_dir/qr_<id>.png.
    """
    os.makedirs(output_dir, exist_ok=True)
    file_name = f"qr_{prescription_id}.png"
    file_path = os.path.join(output_dir, file_name)
    
    # URL that pharmacies can scan to verify authenticity
    verification_url = f"http://localhost:5000/pharmacy/verify/{prescription_id}"
    
    if HAS_QRCODE:
        try:
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(verification_url)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            img.save(file_path)
            return f"uploads/prescriptions/{file_name}"
        except Exception as e:
            print(f"Error generating QR code: {e}")
            
    # Mock text/stub image path if qrcode library is missing or errors out
    print(f"[Warning] qrcode library missing. Prescription QR pointing to {verification_url} will use default placeholder.")
    return "static/images/qr_placeholder.svg"

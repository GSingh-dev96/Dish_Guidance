import os
# pyrefly: ignore [missing-import]
import cv2
import yt_dlp
import math
import random
from flask import Flask, request, jsonify, render_template
from transformers import pipeline
from PIL import Image

app = Flask(__name__)

# Initialize the ML model pipeline. 
# We'll use 'nateraw/food' which is a ViT model trained on Food101 dataset.
print("Loading food classification model... (This may take a minute on first run)")
classifier = pipeline("image-classification", model="nateraw/food")

def extract_frame_from_youtube(youtube_url):
    ydl_opts = {
        'format': 'best', # Gets the best quality video
        'quiet': True,
        'noplaylist': True
    }
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info_dict = ydl.extract_info(youtube_url, download=False)
        video_url = info_dict.get('url', None)
        
    if not video_url:
        raise Exception("Could not extract video URL from YouTube link.")
        
    cap = cv2.VideoCapture(video_url)
    
    # Grab a frame a few seconds in to avoid intro screens
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps or fps < 1:
        fps = 30
    frame_no = int(fps * 5) # 5 seconds in
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_no)
    
    ret, frame = cap.read()
    cap.release()
    
    if not ret:
        raise Exception("Could not read frame from the video stream.")
        
    # Convert from BGR to RGB for PIL
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    pil_image = Image.fromarray(frame_rgb)
    return pil_image

def get_mock_restaurants(lat, lng, dish_name):
    """
    Since we don't have an API key for Yelp/Google Places, 
    we will generate some mock restaurants around the user's location.
    """
    restaurants = []
    modifiers = ["House", "Kitchen", "Bistro", "Express", "Diner", "Place"]
    for i in range(5):
        # Generate a random offset for lat and lng to keep it within ~5km
        # 1 degree of latitude is ~111km. 5km is ~0.045 degrees.
        lat_offset = random.uniform(-0.045, 0.045)
        lng_offset = random.uniform(-0.045, 0.045)
        
        # Format the name based on the dish
        formatted_dish = dish_name.replace("_", " ").title()
        name = f"The {formatted_dish} {random.choice(modifiers)}"
        
        # Mock distance calculation in km
        distance_km = round(math.sqrt(lat_offset**2 + lng_offset**2) * 111, 2)
        
        restaurants.append({
            "name": name,
            "address": f"{random.randint(100, 999)} Main St, Mock City",
            "rating": round(random.uniform(3.5, 5.0), 1),
            "distance": f"{distance_km} km",
            "cuisine": formatted_dish
        })
    
    # Sort by distance
    restaurants.sort(key=lambda x: float(x['distance'].split()[0]))
    return restaurants

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze_video():
    data = request.json
    youtube_url = data.get('youtube_url')
    lat = data.get('lat')
    lng = data.get('lng')
    
    if not youtube_url:
        return jsonify({"error": "No YouTube URL provided"}), 400
        
    try:
        # 1. Extract frame
        image = extract_frame_from_youtube(youtube_url)
        
        # 2. Classify image
        results = classifier(image)
        # The model returns a list of dictionaries, we want the highest scoring one
        top_prediction = results[0]
        dish_name = top_prediction['label']
        confidence = top_prediction['score']
        
        formatted_dish_name = dish_name.replace("_", " ").title()
        
        # 3. Find restaurants
        if lat and lng:
            restaurants = get_mock_restaurants(float(lat), float(lng), formatted_dish_name)
        else:
            restaurants = []
            
        return jsonify({
            "success": True,
            "dish": formatted_dish_name,
            "confidence": round(confidence * 100, 2),
            "restaurants": restaurants
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)

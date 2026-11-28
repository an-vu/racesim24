""" Module providing the tracks a race can run at, and the weather on race day """

import random

# Each track's outline is an SVG path drawn in a 400 x 160 box.
# "direction" says how cars travel along the path: "with" its drawing order, or "against" it
# (the ovals are drawn clockwise and raced counterclockwise).
# "start" is the point closest to the start/finish line; "short" is the name on the picker.
# "photo" is a real photo of the place, with its photographer and license (see
# licenses/track-photos.md).
TRACKS = [
    {
        "id": "daytona",
        "photo": {"file": "images/tracks/daytona.jpg", "credit": "Tim Trad", "license": "Unsplash", "url": "https://unsplash.com/photos/Ur5VN_92g-k"},
        "short": "Daytona",
        "series": "Oval",
        "direction": "against",
        "name": "Daytona International Speedway",
        "location": "Daytona Beach, Florida",
        # Tri-oval: long backstretch on top, a dogleg in the frontstretch at the bottom
        "outline": "M 85 22 L 315 22 A 58 58 0 0 1 315 138 L 200 150 L 85 138 A 58 58 0 0 1 85 22 Z",
        "start": [200, 150],
        "temperature": (68, 88),
    },
    {
        "id": "indianapolis",
        "photo": {"file": "images/tracks/indianapolis.jpg", "credit": "Colin Redwood", "license": "Unsplash", "url": "https://unsplash.com/photos/Q9r_cmRqYEI"},
        "short": "Indianapolis",
        "series": "Oval",
        "direction": "against",
        "name": "Indianapolis Motor Speedway",
        "location": "Speedway, Indiana",
        # Rounded rectangle: two long straights, two short chutes, four flat corners
        "outline": "M 78 24 L 322 24 Q 368 24 370 58 L 370 102 Q 368 136 322 136 "
                   "L 78 136 Q 32 136 30 102 L 30 58 Q 32 24 78 24 Z",
        "start": [215, 136],
        "temperature": (58, 86),
    },
    {
        "id": "bristol",
        "photo": {"file": "images/tracks/bristol.jpg", "credit": "Raniel Diaz", "license": "CC BY 2.0", "url": "https://commons.wikimedia.org/wiki/File:World%27s_fastest_half_mile_-_bristol_motor_speedway_(4464218160).jpg"},
        "short": "Bristol",
        "series": "Oval",
        "direction": "against",
        "name": "Bristol Motor Speedway",
        "location": "Bristol, Tennessee",
        # Short, round oval with steep banking
        "outline": "M 140 22 L 260 22 A 58 58 0 0 1 260 138 L 140 138 A 58 58 0 0 1 140 22 Z",
        "start": [200, 138],
        "temperature": (54, 84),
    },
    {
        "id": "martinsville",
        "photo": {"file": "images/tracks/martinsville.jpg", "credit": "GalaxyTrooper", "license": "CC BY-SA 3.0", "url": "https://commons.wikimedia.org/wiki/File:Martinsville_Speedway,_September_2011_overview.JPG"},
        "short": "Martinsville",
        "series": "Oval",
        "direction": "against",
        "name": "Martinsville Speedway",
        "location": "Ridgeway, Virginia",
        # Paperclip: long straights joined by tight, flat hairpins
        "outline": "M 70 48 L 330 48 A 32 32 0 0 1 330 112 L 70 112 A 32 32 0 0 1 70 48 Z",
        "start": [200, 112],
        "temperature": (52, 80),
    },
    # Formula 1 circuits. Outlines converted from the bacinger/f1-circuits dataset
    # (MIT License, see licenses/f1-circuits-LICENSE.md), traced in race direction
    # from the first point of the data, and turned to fit the wide map where that helps.
    {
        "id": "monaco",
        "photo": {"file": "images/tracks/monaco.jpg", "credit": "Wyatt Simpson", "license": "Unsplash", "url": "https://unsplash.com/photos/y2xqsXa3ivQ"},
        "short": "Monaco",
        "series": "Formula 1",
        "direction": "with",
        "name": "Circuit de Monaco",
        "location": "Monte Carlo, Monaco",
        "outline": "M 277.1 49.6 L 278.9 47.1 L 281.3 45.7 L 285.2 44.3 L 288.2 43.6 L 296.4 42.6 L 340.1 36.0 L 343.2 35.5 L 345.7 36.8 L 347.3 39.8 L 347.6 42.8 L 346.7 46.0 L 344.6 48.6 L 342.7 50.6 L 341.2 52.4 L 340.3 55.3 L 340.0 57.9 L 339.1 62.9 L 337.9 66.9 L 336.9 69.0 L 336.7 70.6 L 337.5 72.0 L 339.2 73.0 L 341.1 72.9 L 342.9 71.8 L 343.4 69.9 L 343.0 67.1 L 344.3 56.1 L 345.1 54.0 L 346.5 52.5 L 348.0 51.8 L 349.5 51.3 L 352.9 52.4 L 357.4 55.0 L 360.0 56.2 L 362.7 57.4 L 366.4 59.2 L 369.6 61.9 L 370.3 64.2 L 368.5 67.3 L 353.8 80.9 L 337.0 93.3 L 325.5 100.3 L 316.3 104.4 L 304.4 107.6 L 293.0 109.0 L 277.9 109.7 L 261.3 105.7 L 252.1 102.5 L 234.7 96.2 L 224.0 91.0 L 209.4 82.0 L 200.6 75.6 L 195.9 72.4 L 194.0 72.9 L 192.9 73.8 L 191.5 74.8 L 189.8 75.4 L 187.5 74.3 L 184.7 72.3 L 183.6 68.1 L 182.2 66.6 L 158.2 48.1 L 146.2 39.1 L 134.9 31.0 L 131.9 28.7 L 129.8 27.2 L 127.1 27.2 L 121.1 29.2 L 115.5 31.4 L 110.3 33.9 L 106.9 36.0 L 101.5 40.2 L 93.2 48.4 L 91.2 50.5 L 90.4 52.5 L 90.3 55.1 L 91.0 59.7 L 91.1 63.1 L 90.1 65.7 L 87.9 68.5 L 73.4 89.0 L 71.1 92.9 L 70.4 94.1 L 69.0 95.3 L 67.2 95.6 L 64.3 95.1 L 61.8 94.2 L 60.2 95.0 L 58.0 97.9 L 54.3 105.5 L 51.7 111.5 L 50.2 116.7 L 48.8 124.2 L 48.8 132.0 L 50.0 136.5 L 51.7 141.2 L 52.6 143.5 L 52.5 145.3 L 50.6 149.0 L 48.7 150.0 L 46.4 149.4 L 38.3 144.7 L 34.2 141.7 L 31.8 139.4 L 30.0 137.0 L 29.7 134.7 L 29.7 133.0 L 31.6 131.0 L 32.9 129.1 L 34.2 126.6 L 35.0 118.5 L 36.6 111.6 L 37.7 106.4 L 41.6 98.2 L 53.6 76.5 L 57.7 69.8 L 62.6 63.0 L 69.8 53.4 L 79.9 41.4 L 87.1 34.2 L 92.9 29.0 L 99.2 23.9 L 104.2 21.0 L 109.0 18.6 L 111.8 17.0 L 114.0 15.4 L 116.8 12.3 L 118.6 10.5 L 120.2 10.0 L 122.4 10.8 L 126.9 13.5 L 130.3 16.7 L 135.3 20.6 L 142.3 26.0 L 148.8 30.5 L 166.9 40.4 L 176.9 46.1 L 185.2 52.1 L 190.5 56.6 L 195.7 59.0 L 212.1 64.9 L 218.9 67.7 L 227.6 73.2 L 234.4 78.3 L 241.0 83.0 L 245.3 85.1 L 251.6 86.5 L 258.4 86.4 L 263.3 85.3 L 267.2 83.1 L 270.3 79.7 L 272.8 76.1 L 275.0 71.5 L 276.6 66.8 L 276.0 62.3 L 275.8 57.6 L 275.7 55.4 L 275.7 53.3 L 277.1 49.6 Z",
        "start": [277.1, 49.6],
        "temperature": (60, 80),
    },
    {
        "id": "silverstone",
        "photo": {"file": "images/tracks/silverstone.jpg", "credit": "Jeff Cooper", "license": "Unsplash", "url": "https://unsplash.com/photos/S9v4rGtr0JY"},
        "short": "Silverstone",
        "series": "Formula 1",
        "direction": "with",
        "name": "Silverstone Circuit",
        "location": "Silverstone, England",
        "outline": "M 264.6 28.6 L 280.3 41.8 L 282.7 44.5 L 284.0 47.1 L 284.4 49.2 L 284.2 52.5 L 283.1 55.5 L 281.4 58.8 L 278.1 64.3 L 275.0 69.6 L 271.0 75.0 L 268.3 78.2 L 261.5 85.7 L 255.6 92.0 L 253.4 94.6 L 252.1 97.8 L 250.7 102.6 L 249.7 105.1 L 248.3 106.4 L 246.4 107.6 L 237.5 111.6 L 234.8 114.1 L 233.3 116.3 L 232.6 118.8 L 231.7 124.5 L 230.7 126.6 L 228.9 128.5 L 226.9 129.7 L 223.6 130.1 L 220.4 129.6 L 216.3 128.5 L 213.1 127.7 L 210.4 127.6 L 206.0 128.7 L 196.9 131.5 L 147.2 146.2 L 132.5 149.4 L 128.7 150.0 L 126.2 149.9 L 123.9 149.1 L 121.9 147.9 L 120.6 146.3 L 119.3 144.3 L 118.5 142.4 L 118.3 140.2 L 118.8 137.6 L 119.1 136.7 L 120.9 131.7 L 122.2 127.0 L 122.8 122.6 L 123.1 119.8 L 123.2 116.7 L 123.3 111.6 L 124.4 99.2 L 124.2 98.3 L 123.5 97.4 L 122.4 97.0 L 117.8 96.8 L 116.7 96.3 L 116.0 95.4 L 115.6 94.4 L 115.6 92.5 L 115.6 90.4 L 116.0 87.5 L 116.9 84.7 L 118.1 82.2 L 119.6 79.5 L 120.4 78.6 L 121.4 77.9 L 122.7 77.6 L 125.6 76.9 L 165.3 71.7 L 174.2 70.6 L 175.9 70.4 L 178.2 70.9 L 180.3 72.2 L 181.7 73.5 L 183.5 75.6 L 188.0 81.7 L 189.5 83.7 L 191.2 85.6 L 193.6 87.3 L 195.9 88.7 L 198.6 89.5 L 218.3 91.7 L 219.5 92.0 L 220.8 92.4 L 221.8 93.2 L 222.2 94.1 L 222.3 95.3 L 222.0 96.4 L 217.3 104.8 L 217.0 106.3 L 217.2 107.6 L 218.0 108.6 L 219.5 109.1 L 220.9 108.9 L 222.2 108.5 L 225.1 107.1 L 227.5 105.9 L 229.8 104.6 L 231.8 103.1 L 233.8 101.5 L 235.5 99.4 L 236.0 98.2 L 236.1 96.2 L 233.0 28.1 L 232.7 26.5 L 232.0 24.4 L 230.6 22.6 L 228.7 21.0 L 226.1 20.1 L 224.7 20.3 L 223.1 21.0 L 216.5 26.2 L 214.9 27.0 L 213.0 27.1 L 211.1 26.4 L 209.4 25.2 L 208.3 23.2 L 207.9 21.3 L 208.1 19.7 L 208.6 18.1 L 209.7 16.9 L 211.1 15.9 L 213.9 14.8 L 227.6 10.3 L 230.8 10.0 L 233.7 10.0 L 237.6 10.3 L 240.4 10.8 L 243.4 12.0 L 245.9 13.3 L 250.3 16.7 L 264.6 28.6 Z",
        "start": [264.6, 28.6],
        "temperature": (54, 77),
    },
    {
        "id": "spa",
        "photo": {"file": "images/tracks/spa.jpg", "credit": "Jo Raymaekers", "license": "Unsplash", "url": "https://unsplash.com/photos/uvNm--huV48"},
        "short": "Spa",
        "series": "Formula 1",
        "direction": "with",
        "name": "Circuit de Spa-Francorchamps",
        "location": "Stavelot, Belgium",
        "outline": "M 131.6 24.4 L 111.9 19.1 L 111.3 18.6 L 111.1 17.8 L 111.5 16.9 L 112.5 16.4 L 116.0 15.2 L 124.5 12.2 L 128.9 11.2 L 133.9 10.4 L 138.6 10.0 L 142.8 10.2 L 166.8 12.3 L 168.3 12.2 L 170.4 11.7 L 174.3 10.9 L 176.3 10.9 L 178.6 11.4 L 180.4 12.1 L 182.2 13.2 L 185.1 15.5 L 186.2 16.2 L 187.4 16.8 L 189.1 17.3 L 203.2 20.5 L 212.1 22.5 L 215.1 23.6 L 217.2 24.6 L 220.4 26.3 L 239.7 37.0 L 269.1 53.2 L 276.2 57.2 L 277.1 58.0 L 278.0 59.2 L 278.2 60.5 L 278.1 61.9 L 277.7 63.4 L 277.6 64.6 L 277.9 65.6 L 278.6 66.9 L 279.6 67.9 L 286.9 72.5 L 287.9 73.5 L 288.6 74.6 L 288.9 76.4 L 288.7 77.9 L 284.1 103.4 L 283.5 104.7 L 282.6 105.7 L 281.3 106.4 L 279.9 106.6 L 278.5 106.4 L 277.4 105.7 L 276.4 104.9 L 275.8 103.7 L 275.4 102.3 L 275.6 100.9 L 278.1 90.3 L 278.1 88.8 L 277.8 87.7 L 277.1 86.7 L 275.9 85.7 L 265.2 80.4 L 261.1 78.0 L 249.1 69.9 L 242.3 65.0 L 241.1 64.3 L 239.6 63.7 L 238.1 63.4 L 236.2 63.5 L 234.5 63.8 L 232.9 64.5 L 231.4 65.6 L 227.2 69.2 L 225.9 70.9 L 224.9 72.7 L 224.1 74.7 L 223.7 76.6 L 223.6 79.1 L 224.0 81.2 L 224.9 83.8 L 230.4 96.9 L 235.4 108.5 L 236.0 110.5 L 236.0 112.3 L 235.5 114.1 L 234.7 115.6 L 233.6 116.7 L 232.3 117.5 L 231.0 118.0 L 228.4 118.6 L 227.0 119.2 L 225.6 120.2 L 224.5 121.5 L 223.8 123.0 L 223.5 124.6 L 223.6 126.0 L 223.9 127.7 L 227.4 143.4 L 227.3 144.6 L 227.0 145.7 L 226.3 146.8 L 225.2 147.8 L 224.0 148.2 L 216.8 149.4 L 212.6 150.0 L 211.2 149.8 L 209.6 149.5 L 208.3 148.9 L 207.0 148.1 L 205.8 147.0 L 204.6 145.5 L 203.9 143.9 L 203.0 141.9 L 201.5 138.8 L 200.4 134.8 L 199.8 131.1 L 199.5 126.0 L 199.6 118.2 L 200.1 114.0 L 200.9 110.9 L 205.8 95.4 L 206.3 93.0 L 206.6 90.5 L 206.7 88.0 L 206.5 85.5 L 206.1 83.1 L 205.0 79.2 L 203.7 75.6 L 200.5 67.5 L 199.8 65.8 L 198.7 64.2 L 197.1 62.5 L 195.4 61.3 L 190.0 58.9 L 184.1 56.3 L 176.8 53.0 L 174.3 51.5 L 171.5 49.6 L 169.0 47.7 L 167.0 46.1 L 157.8 38.1 L 157.4 37.4 L 157.3 36.7 L 157.7 36.0 L 158.7 35.2 L 159.7 34.3 L 160.2 33.5 L 160.1 32.7 L 159.7 32.0 L 158.8 31.6 L 150.2 29.5 L 131.6 24.4 Z",
        "start": [131.6, 24.4],
        "temperature": (50, 75),
    },
    {
        "id": "monza",
        "photo": {"file": "images/tracks/monza.jpg", "credit": "Isaac Maffeis", "license": "Unsplash", "url": "https://unsplash.com/photos/DjV_RWqLOv0"},
        "short": "Monza",
        "series": "Formula 1",
        "direction": "with",
        "name": "Autodromo Nazionale Monza",
        "location": "Monza, Italy",
        "outline": "M 133.2 80.5 L 167.7 51.3 L 182.3 39.2 L 183.0 38.8 L 183.7 38.9 L 184.2 39.3 L 184.7 39.9 L 185.2 40.5 L 185.8 41.0 L 186.4 41.1 L 187.1 40.9 L 187.5 40.7 L 187.9 40.3 L 193.2 31.1 L 195.0 28.8 L 196.6 26.9 L 198.7 25.1 L 208.9 16.4 L 210.8 15.1 L 212.5 14.0 L 214.6 12.9 L 217.0 11.9 L 219.4 11.1 L 222.4 10.4 L 225.1 10.1 L 228.4 10.0 L 231.7 10.2 L 235.0 10.8 L 238.3 11.7 L 241.8 12.8 L 245.0 14.4 L 248.3 16.2 L 251.8 18.7 L 255.1 21.4 L 267.8 32.1 L 283.0 45.6 L 283.9 46.4 L 284.6 46.6 L 285.4 46.6 L 287.5 45.4 L 288.2 45.1 L 288.8 45.1 L 289.6 45.5 L 291.9 47.1 L 294.5 48.8 L 298.5 50.8 L 316.4 59.7 L 317.8 60.6 L 318.9 61.7 L 319.8 63.0 L 320.2 64.0 L 320.5 65.2 L 320.7 66.3 L 320.7 68.1 L 320.4 69.3 L 319.8 70.6 L 319.0 71.7 L 313.2 78.7 L 303.4 90.7 L 302.4 91.6 L 301.6 92.1 L 300.8 92.4 L 300.0 92.3 L 298.6 92.0 L 285.1 88.0 L 273.9 84.9 L 267.0 82.9 L 263.6 82.0 L 259.5 81.2 L 256.4 80.8 L 253.6 80.6 L 239.1 79.5 L 228.6 79.0 L 206.6 77.6 L 193.4 76.8 L 191.5 76.8 L 190.5 77.0 L 189.8 77.6 L 189.0 78.3 L 187.7 80.2 L 186.8 81.2 L 185.5 82.4 L 184.7 83.0 L 183.6 83.7 L 182.1 84.3 L 180.4 84.7 L 178.4 84.8 L 176.4 84.7 L 174.9 84.5 L 173.9 84.5 L 172.9 84.9 L 171.3 85.9 L 164.7 91.0 L 157.7 96.5 L 95.7 146.9 L 93.5 148.7 L 92.3 149.4 L 90.9 149.9 L 89.4 150.0 L 88.0 150.0 L 86.2 149.6 L 84.6 148.9 L 83.1 147.8 L 82.0 146.5 L 81.2 145.3 L 80.4 143.6 L 79.8 141.8 L 79.5 140.3 L 79.3 138.4 L 79.4 136.0 L 79.7 134.0 L 80.2 132.0 L 81.1 129.9 L 82.1 127.7 L 83.4 125.6 L 84.6 123.9 L 86.5 121.5 L 88.7 119.3 L 90.7 117.2 L 94.7 113.0 L 98.2 109.4 L 102.2 105.6 L 107.7 100.9 L 125.5 86.5 L 133.2 80.5 Z",
        "start": [133.2, 80.5],
        "temperature": (64, 88),
    },
    {
        "id": "suzuka",
        "photo": {"file": "images/tracks/suzuka.jpg", "credit": "Patrick", "license": "Unsplash", "url": "https://unsplash.com/photos/4Zv17WgCWkQ"},
        "short": "Suzuka",
        "series": "Formula 1",
        "direction": "with",
        "name": "Suzuka International Racing Course",
        "location": "Suzuka, Japan",
        "outline": "M 326.3 65.1 L 352.6 87.4 L 383.5 114.0 L 386.4 116.9 L 388.3 120.1 L 389.5 123.1 L 390.0 126.1 L 390.0 128.5 L 388.7 138.2 L 387.7 140.8 L 385.9 143.0 L 384.4 144.3 L 381.4 145.6 L 378.6 146.0 L 375.3 145.5 L 372.0 143.7 L 368.3 139.8 L 349.3 119.5 L 346.0 117.6 L 343.5 117.2 L 339.7 117.2 L 331.9 118.5 L 327.8 118.1 L 324.7 116.6 L 322.2 114.5 L 320.8 112.2 L 315.0 99.5 L 312.9 96.4 L 310.1 93.9 L 307.0 92.4 L 303.3 91.4 L 299.7 91.4 L 290.7 92.8 L 286.4 92.8 L 283.3 91.9 L 280.0 90.1 L 277.2 87.4 L 275.3 84.4 L 274.2 81.4 L 273.7 78.5 L 273.8 75.9 L 276.1 63.0 L 276.4 60.5 L 275.9 57.2 L 275.1 55.2 L 273.3 52.3 L 271.1 50.0 L 267.4 48.2 L 263.0 46.7 L 257.8 45.1 L 253.2 44.2 L 249.9 43.9 L 245.4 43.9 L 240.4 44.7 L 236.4 45.6 L 233.3 47.0 L 230.8 48.6 L 227.0 51.1 L 223.0 54.4 L 218.7 59.4 L 215.6 64.2 L 202.6 87.2 L 201.9 88.5 L 199.4 89.6 L 175.6 96.0 L 174.1 96.1 L 172.2 95.2 L 171.2 93.5 L 170.6 91.9 L 164.3 77.5 L 154.4 50.0 L 152.5 45.0 L 151.9 42.4 L 151.6 39.6 L 151.7 36.7 L 152.3 33.6 L 153.0 30.5 L 155.3 20.9 L 155.5 19.4 L 155.0 18.2 L 154.0 17.2 L 152.6 16.6 L 151.1 16.3 L 149.7 16.7 L 148.3 18.1 L 147.3 20.2 L 143.4 31.0 L 140.0 39.2 L 137.8 44.2 L 135.8 47.5 L 134.0 49.7 L 130.8 53.3 L 127.3 56.0 L 123.5 58.0 L 116.6 60.2 L 109.9 61.7 L 104.8 62.2 L 98.6 62.0 L 91.7 61.3 L 83.8 59.8 L 78.8 58.5 L 74.3 56.7 L 70.0 54.6 L 65.4 51.7 L 60.5 47.9 L 57.1 44.4 L 53.9 40.5 L 45.0 25.5 L 40.6 19.1 L 38.4 16.5 L 35.8 14.8 L 32.7 14.0 L 29.1 14.0 L 24.9 14.8 L 21.2 16.1 L 17.5 17.6 L 14.1 19.7 L 11.5 22.6 L 10.2 25.8 L 10.0 28.8 L 10.8 32.3 L 12.1 34.9 L 13.8 37.3 L 16.3 39.2 L 21.0 42.3 L 26.8 45.6 L 32.5 49.1 L 39.6 52.7 L 47.6 56.4 L 55.8 59.7 L 64.6 62.1 L 72.6 64.6 L 80.7 66.1 L 93.7 68.2 L 108.0 71.1 L 125.3 73.9 L 142.4 76.2 L 154.3 78.1 L 169.7 81.0 L 173.2 81.3 L 176.5 80.8 L 179.8 79.5 L 183.1 78.0 L 188.7 74.6 L 193.9 70.8 L 198.1 67.0 L 202.3 62.4 L 209.9 52.2 L 220.3 38.4 L 223.3 34.9 L 225.5 32.7 L 227.5 30.8 L 228.9 29.6 L 229.7 29.3 L 231.0 29.6 L 234.2 31.6 L 236.6 33.0 L 238.3 33.2 L 239.8 32.6 L 241.4 31.1 L 244.0 27.8 L 246.9 24.8 L 250.4 22.5 L 255.0 21.3 L 259.3 20.8 L 264.0 20.9 L 268.9 21.9 L 273.1 23.0 L 278.5 25.5 L 283.6 28.8 L 288.9 33.0 L 326.3 65.1 Z",
        "start": [326.3, 65.1],
        "temperature": (58, 80),
    },
    {
        "id": "interlagos",
        "photo": {"file": "images/tracks/interlagos.jpg", "credit": "Gabriela Testa", "license": "Unsplash", "url": "https://unsplash.com/photos/GY9ZVAiYPz4"},
        "short": "Interlagos",
        "series": "Formula 1",
        "direction": "with",
        "name": "Autódromo José Carlos Pace",
        "location": "São Paulo, Brazil",
        "outline": "M 151.0 79.2 L 132.4 110.8 L 130.4 114.1 L 129.6 116.4 L 128.8 120.2 L 128.9 121.7 L 129.6 123.3 L 130.8 124.4 L 132.3 125.4 L 133.3 125.7 L 137.2 125.9 L 141.3 125.7 L 142.7 125.9 L 144.0 126.5 L 145.1 127.5 L 146.1 129.5 L 147.3 134.5 L 148.8 138.1 L 150.2 140.4 L 151.7 142.3 L 153.1 144.0 L 155.7 146.0 L 157.8 147.3 L 160.7 148.7 L 163.9 149.6 L 167.5 150.0 L 170.8 149.9 L 173.9 149.4 L 176.5 148.6 L 179.2 147.5 L 192.5 140.4 L 198.9 136.6 L 209.8 130.1 L 223.6 121.8 L 246.6 108.4 L 254.8 103.6 L 260.6 100.2 L 263.3 98.6 L 264.9 97.5 L 266.0 96.1 L 266.6 94.9 L 266.9 93.2 L 266.5 91.1 L 265.7 89.0 L 264.1 86.5 L 259.1 79.1 L 256.9 76.4 L 255.3 75.0 L 253.2 73.4 L 250.9 72.2 L 248.5 71.5 L 246.1 70.9 L 243.5 70.7 L 240.5 70.8 L 236.1 71.3 L 221.3 73.6 L 212.3 75.1 L 204.6 76.4 L 196.6 77.5 L 192.3 78.2 L 188.9 78.7 L 186.9 78.8 L 185.1 78.4 L 183.0 77.4 L 181.1 75.9 L 178.6 73.3 L 177.1 71.3 L 176.2 69.5 L 175.6 67.8 L 174.6 64.5 L 174.5 62.6 L 174.7 61.0 L 175.4 59.0 L 176.6 56.7 L 178.6 53.5 L 180.5 50.5 L 184.3 45.4 L 186.0 43.4 L 187.8 41.6 L 189.7 40.6 L 191.1 40.6 L 191.9 40.9 L 192.7 41.3 L 193.6 42.0 L 194.3 43.1 L 194.9 44.4 L 195.5 48.9 L 195.9 50.5 L 196.3 51.6 L 197.0 52.6 L 197.7 53.5 L 198.7 54.2 L 200.3 55.0 L 202.8 55.2 L 204.8 54.8 L 206.4 54.0 L 207.6 53.0 L 208.7 51.5 L 209.2 50.1 L 209.7 47.4 L 209.7 45.4 L 209.6 38.6 L 209.9 34.8 L 210.5 31.7 L 212.0 28.4 L 214.4 24.7 L 215.9 22.6 L 217.4 20.8 L 218.8 19.5 L 220.3 19.1 L 221.3 19.0 L 222.2 19.5 L 222.9 19.9 L 223.6 20.8 L 224.1 22.0 L 223.5 31.1 L 223.1 38.7 L 223.2 39.9 L 223.6 42.2 L 224.3 44.0 L 225.1 45.3 L 226.1 46.8 L 227.2 48.1 L 228.5 49.5 L 231.0 51.3 L 233.1 52.4 L 235.9 53.2 L 239.0 53.5 L 241.3 53.2 L 243.8 52.8 L 251.0 51.2 L 259.3 49.1 L 268.5 46.9 L 269.4 46.5 L 270.2 45.8 L 270.8 44.8 L 271.2 43.5 L 271.1 42.0 L 270.3 39.2 L 268.6 35.6 L 265.2 28.1 L 264.4 26.8 L 263.3 25.2 L 260.3 22.8 L 257.5 20.8 L 251.1 16.7 L 248.8 15.6 L 243.9 13.6 L 241.5 12.6 L 235.2 10.8 L 232.5 10.2 L 229.9 10.1 L 227.2 10.0 L 224.8 10.2 L 222.2 10.8 L 219.3 11.8 L 216.4 13.2 L 210.8 16.4 L 204.1 20.7 L 198.1 25.0 L 191.1 29.1 L 186.0 32.3 L 182.3 34.3 L 180.0 36.2 L 177.1 38.9 L 173.8 42.5 L 171.7 45.4 L 169.4 48.9 L 166.3 54.2 L 156.0 70.8 L 151.0 79.2 Z",
        "start": [151.0, 79.2],
        "temperature": (62, 86),
    },
    {
        "id": "nurburgring",
        "photo": {"file": "images/tracks/nurburgring.jpg", "credit": "Luca Hooijer", "license": "Unsplash", "url": "https://unsplash.com/photos/1jBZY43Jdb4"},
        "short": "Nürburgring",
        "series": "Formula 1",
        "direction": "with",
        "name": "Nürburgring",
        "location": "Nürburg, Germany",
        "outline": "M 333.2 90.2 L 252.1 91.0 L 235.6 90.9 L 228.5 89.9 L 221.6 88.9 L 206.9 86.2 L 204.9 84.6 L 204.3 82.8 L 205.2 80.8 L 207.7 79.1 L 213.5 75.7 L 219.4 73.7 L 230.2 70.5 L 232.1 69.2 L 234.1 67.0 L 235.7 64.0 L 236.3 60.3 L 236.1 57.3 L 235.1 54.4 L 233.4 51.8 L 231.8 50.3 L 221.2 42.5 L 215.9 39.4 L 210.9 36.9 L 206.5 35.8 L 203.6 35.7 L 201.6 36.5 L 199.4 38.6 L 197.8 41.1 L 197.8 44.7 L 199.6 47.9 L 204.2 52.1 L 206.6 54.6 L 207.3 56.7 L 207.1 59.6 L 205.6 61.7 L 200.8 65.8 L 193.4 71.6 L 180.8 80.5 L 174.3 84.9 L 168.7 88.7 L 164.7 91.0 L 150.2 98.3 L 136.4 105.6 L 132.1 107.8 L 130.2 109.3 L 128.6 110.7 L 127.0 113.2 L 126.0 115.7 L 125.3 118.6 L 125.4 121.7 L 125.8 123.6 L 128.3 130.8 L 131.5 139.3 L 131.9 142.2 L 131.3 144.6 L 130.5 146.3 L 129.0 147.9 L 128.0 148.6 L 125.5 150.0 L 121.9 149.9 L 110.8 146.5 L 95.8 142.4 L 88.3 140.8 L 80.5 139.5 L 67.0 138.8 L 59.5 138.8 L 51.8 139.6 L 44.0 140.6 L 36.5 142.1 L 21.5 145.9 L 17.9 146.0 L 15.2 144.7 L 13.4 143.0 L 12.1 140.5 L 11.7 137.7 L 12.2 135.0 L 13.7 132.7 L 15.6 130.8 L 18.2 129.7 L 24.1 129.7 L 71.5 129.7 L 77.1 129.7 L 79.8 129.1 L 83.0 127.9 L 86.3 125.9 L 90.0 122.6 L 92.6 118.9 L 95.8 112.3 L 97.9 109.4 L 102.1 105.3 L 106.2 102.6 L 149.2 80.5 L 167.9 70.8 L 175.0 66.8 L 176.6 64.7 L 177.6 61.4 L 177.7 59.6 L 177.2 58.0 L 167.3 32.1 L 167.0 28.3 L 167.6 25.4 L 169.1 22.7 L 171.8 19.7 L 174.2 18.2 L 177.3 17.2 L 182.9 16.5 L 216.6 13.3 L 250.0 10.0 L 253.0 10.3 L 256.6 10.9 L 260.7 12.4 L 274.7 20.1 L 335.2 55.5 L 336.4 55.5 L 337.4 54.6 L 338.5 52.6 L 339.9 50.4 L 341.6 49.4 L 344.8 50.2 L 356.7 54.6 L 363.2 58.3 L 384.6 71.6 L 387.1 74.1 L 388.3 77.6 L 388.1 81.2 L 387.3 83.8 L 386.0 85.7 L 383.5 88.1 L 380.4 89.7 L 334.0 90.2 L 334.0 90.2 L 333.2 90.2 Z",
        "start": [333.2, 90.2],
        "temperature": (48, 72),
    },
    {
        "id": "cota",
        "photo": {"file": "images/tracks/cota.jpg", "credit": "Harlie Raethel", "license": "Unsplash", "url": "https://unsplash.com/photos/fjVnFfC1-BY"},
        "short": "Austin",
        "series": "Formula 1",
        "direction": "with",
        "name": "Circuit of the Americas",
        "location": "Austin, Texas",
        "outline": "M 58.2 94.7 L 76.3 131.1 L 81.6 140.3 L 86.1 146.9 L 87.9 149.0 L 88.6 149.7 L 89.7 150.0 L 90.8 149.9 L 91.9 149.2 L 92.6 148.5 L 92.9 147.5 L 95.1 126.6 L 96.2 116.9 L 96.9 114.2 L 97.8 111.9 L 99.1 109.4 L 100.7 107.2 L 103.0 104.6 L 105.6 102.7 L 108.1 101.1 L 111.3 99.7 L 114.4 99.1 L 118.4 98.7 L 140.0 96.1 L 148.9 95.0 L 151.0 94.2 L 153.1 93.0 L 154.9 92.1 L 156.7 90.5 L 158.2 89.1 L 162.4 84.9 L 164.3 83.8 L 166.7 82.6 L 169.3 82.2 L 171.3 82.1 L 176.0 82.4 L 179.8 82.3 L 182.2 81.8 L 183.9 80.9 L 185.8 79.6 L 187.2 77.5 L 189.6 74.1 L 191.0 71.8 L 192.8 69.5 L 194.5 67.9 L 196.3 66.5 L 198.5 65.3 L 200.6 64.3 L 203.6 63.5 L 206.8 62.8 L 210.0 62.6 L 213.4 62.7 L 216.0 63.2 L 218.0 64.1 L 219.6 64.9 L 221.8 66.9 L 234.8 82.1 L 236.1 83.5 L 237.8 84.3 L 239.3 84.3 L 243.5 83.9 L 248.8 82.6 L 252.9 81.0 L 257.5 78.6 L 260.7 77.1 L 263.3 76.5 L 265.8 76.6 L 267.6 76.9 L 269.8 78.0 L 272.1 79.9 L 273.6 81.9 L 274.4 84.3 L 274.8 85.8 L 275.0 87.6 L 275.1 89.5 L 275.7 91.3 L 276.9 92.5 L 278.2 93.2 L 311.0 100.4 L 313.2 100.7 L 314.7 100.6 L 316.0 100.2 L 343.2 87.2 L 367.1 75.8 L 376.5 71.0 L 380.9 67.8 L 381.6 66.8 L 381.8 65.6 L 381.3 64.7 L 380.8 63.7 L 379.9 62.9 L 378.8 62.5 L 377.1 62.2 L 340.6 57.5 L 315.5 53.4 L 288.3 48.0 L 256.4 40.2 L 236.7 34.7 L 218.7 29.3 L 166.3 11.6 L 160.3 10.0 L 159.4 10.1 L 158.7 10.9 L 158.4 11.7 L 158.7 13.0 L 160.2 18.2 L 164.3 39.0 L 165.5 49.4 L 165.3 50.7 L 164.2 52.3 L 162.9 53.2 L 161.2 53.5 L 160.0 53.3 L 157.7 52.6 L 148.9 47.5 L 148.2 46.6 L 147.7 45.5 L 147.4 44.3 L 147.2 42.7 L 147.8 36.7 L 147.9 34.3 L 147.5 31.8 L 144.3 22.8 L 143.7 21.6 L 142.9 20.7 L 141.9 20.0 L 136.2 16.7 L 134.9 16.2 L 134.0 16.3 L 132.9 16.8 L 132.1 17.8 L 131.9 19.3 L 134.2 44.5 L 134.8 55.4 L 134.0 58.0 L 132.8 60.3 L 131.6 62.1 L 130.2 63.7 L 127.2 66.7 L 123.6 69.8 L 121.7 70.8 L 119.0 71.3 L 116.2 71.4 L 104.8 71.3 L 102.7 70.9 L 100.7 70.1 L 97.4 68.2 L 94.3 66.2 L 91.6 63.7 L 88.8 60.7 L 86.5 57.4 L 85.2 54.9 L 84.9 51.9 L 81.2 31.7 L 77.7 17.1 L 77.1 15.5 L 76.0 14.3 L 74.5 13.2 L 73.0 12.6 L 70.6 12.2 L 67.8 11.8 L 65.3 11.7 L 23.3 10.7 L 20.7 11.1 L 19.3 12.1 L 18.3 13.2 L 18.2 14.4 L 18.6 15.7 L 19.1 17.1 L 30.5 40.3 L 58.2 94.7 Z",
        "start": [58.2, 94.7],
        "temperature": (62, 92),
    },
]

# Race-day conditions and how often each one comes up
CONDITIONS = [
    ("Sunny", 40),
    ("Partly Cloudy", 30),
    ("Cloudy", 18),
    ("Rain", 12),
]


# Local start times (minutes after midnight) and how often each comes up. A race lasts
# a bit over two hours, so the later starts run through sunset into the night.
START_TIMES = [
    (11 * 60, 1),
    (13 * 60, 2),
    (14 * 60 + 30, 2),
    (16 * 60, 2),
    (17 * 60 + 30, 2),
    (19 * 60, 2),
    (20 * 60 + 30, 1),
]

TRACK_IDS = {track["id"] for track in TRACKS}


def pick_race_day(rng=random, track_id=None):
    """
    Picks a track and the weather for a new race.

    Args:
        rng: Source of randomness (anything with choice, choices and randint), for tests.
        track_id (str, optional): The track the players chose. Any track at random if None.

    Returns:
        dict: The track's id, name, location, outline and start point, the local start
              time ("start_time", minutes after midnight), plus a "weather" dict with the
              condition, temperature, day's high and low (Fahrenheit), and whether the
              track surface is dry or wet.
    """
    if track_id is None:
        track = rng.choice(TRACKS)
    else:
        track = next(t for t in TRACKS if t["id"] == track_id)
    condition = rng.choices([name for name, _ in CONDITIONS], weights=[weight for _, weight in CONDITIONS])[0]

    coolest, warmest = track["temperature"]
    if condition == "Rain":
        warmest -= 8  # rainy days run cooler
    high = rng.randint(coolest + 10, warmest)
    low = high - rng.randint(8, 14)
    temperature = rng.randint(low + 2, high)

    return {
        "id": track["id"],
        "short": track["short"],
        "series": track["series"],
        "direction": track["direction"],
        "name": track["name"],
        "location": track["location"],
        "outline": track["outline"],
        "photo": track["photo"],
        "start": track["start"],
        "start_time": rng.choices([time for time, _ in START_TIMES], weights=[weight for _, weight in START_TIMES])[0],
        "weather": {
            "condition": condition,
            "temperature": temperature,
            "high": high,
            "low": low,
            "surface": "Wet" if condition == "Rain" else "Dry",
        },
    }

""" Module providing the tracks a race can run at, and the weather on race day """

import json
import os
import random
from backend import weather

# Each track's outline is an SVG path drawn in a 400 x 160 box.
# "direction" says how cars travel along the path: "with" its drawing order, or "against" it
# (the ovals are drawn clockwise and raced counterclockwise).
# "start" is the point closest to the start/finish line; "short" is the name on the picker.
# "coords" is the track's latitude and longitude, for the globe on the setup page.
# "km" is the length of a lap (the real one, where the track is real).
# "lap" is a lap at race pace, in seconds, for the cars that really race there: stock cars at
# the ovals, Formula 1 cars at the circuits (backend.modes turns it into other cars' laps).
# "photo" is a photo of the place (or, for the made-up tracks, of the kind of place).
# "temperature" is the range of the day's high; "extremes" is the wild weather the place can
# get and how often, on top of the everyday kinds (see backend/weather.py).
TRACKS = [
    {
        "id": "daytona",
        "km": 4.023,
        "lap": 47.5,
        "coords": [29.185, -81.07],
        "photo": "images/tracks/daytona.jpg",
        "short": "Daytona",
        "series": "Oval",
        "direction": "against",
        "name": "Daytona International Speedway",
        "location": "Daytona Beach, Florida",
        # Tri-oval: long backstretch on top, a dogleg in the frontstretch at the bottom
        "outline": "M 85 22 L 315 22 A 58 58 0 0 1 315 138 L 200 150 L 85 138 A 58 58 0 0 1 85 22 Z",
        "start": [200, 150],
        "temperature": (68, 88),
        "extremes": {"Thunderstorm": 8, "Downpour": 5, "Heatwave": 6, "Fog": 2},
    },
    {
        "id": "indianapolis",
        "km": 4.023,
        "lap": 50.5,
        "coords": [39.795, -86.235],
        "photo": "images/tracks/indianapolis.jpg",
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
        "extremes": {"Thunderstorm": 7, "Hail": 4, "Snow": 4, "Blizzard": 2, "Fog": 3},
    },
    {
        "id": "bristol",
        "km": 0.858,
        "lap": 15.6,
        "coords": [36.516, -82.257],
        "photo": "images/tracks/bristol.jpg",
        "short": "Bristol",
        "series": "Oval",
        "direction": "against",
        "name": "Bristol Motor Speedway",
        "location": "Bristol, Tennessee",
        # Short, round oval with steep banking
        "outline": "M 140 22 L 260 22 A 58 58 0 0 1 260 138 L 140 138 A 58 58 0 0 1 140 22 Z",
        "start": [200, 138],
        "temperature": (54, 84),
        "extremes": {"Thunderstorm": 5, "Snow": 5, "Blizzard": 2, "Fog": 4, "Hail": 3},
    },
    {
        "id": "martinsville",
        "km": 0.847,
        "lap": 20.2,
        "coords": [36.634, -79.851],
        "photo": "images/tracks/martinsville.jpg",
        "short": "Martinsville",
        "series": "Oval",
        "direction": "against",
        "name": "Martinsville Speedway",
        "location": "Ridgeway, Virginia",
        # Paperclip: long straights joined by tight, flat hairpins
        "outline": "M 70 48 L 330 48 A 32 32 0 0 1 330 112 L 70 112 A 32 32 0 0 1 70 48 Z",
        "start": [200, 112],
        "temperature": (52, 80),
        "extremes": {"Thunderstorm": 5, "Snow": 4, "Fog": 5, "Hail": 3},
    },
    # Formula 1 circuits. Outlines converted from an open circuit dataset (its license is
    # in licenses/), traced from the first point of the data, and turned to fit the wide
    # map where that helps.
    {
        "id": "monaco",
        "km": 3.337,
        "lap": 76.0,
        "coords": [43.735, 7.421],
        "photo": "images/tracks/monaco.jpg",
        "short": "Monaco",
        "series": "Formula 1",
        "direction": "with",
        "name": "Circuit de Monaco",
        "location": "Monte Carlo, Monaco",
        "outline": "M 277.1 49.6 L 278.9 47.1 L 281.3 45.7 L 285.2 44.3 L 288.2 43.6 L 296.4 42.6 L 340.1 36.0 L 343.2 35.5 L 345.7 36.8 L 347.3 39.8 L 347.6 42.8 L 346.7 46.0 L 344.6 48.6 L 342.7 50.6 L 341.2 52.4 L 340.3 55.3 L 340.0 57.9 L 339.1 62.9 L 337.9 66.9 L 336.9 69.0 L 336.7 70.6 L 337.5 72.0 L 339.2 73.0 L 341.1 72.9 L 342.9 71.8 L 343.4 69.9 L 343.0 67.1 L 344.3 56.1 L 345.1 54.0 L 346.5 52.5 L 348.0 51.8 L 349.5 51.3 L 352.9 52.4 L 357.4 55.0 L 360.0 56.2 L 362.7 57.4 L 366.4 59.2 L 369.6 61.9 L 370.3 64.2 L 368.5 67.3 L 353.8 80.9 L 337.0 93.3 L 325.5 100.3 L 316.3 104.4 L 304.4 107.6 L 293.0 109.0 L 277.9 109.7 L 261.3 105.7 L 252.1 102.5 L 234.7 96.2 L 224.0 91.0 L 209.4 82.0 L 200.6 75.6 L 195.9 72.4 L 194.0 72.9 L 192.9 73.8 L 191.5 74.8 L 189.8 75.4 L 187.5 74.3 L 184.7 72.3 L 183.6 68.1 L 182.2 66.6 L 158.2 48.1 L 146.2 39.1 L 134.9 31.0 L 131.9 28.7 L 129.8 27.2 L 127.1 27.2 L 121.1 29.2 L 115.5 31.4 L 110.3 33.9 L 106.9 36.0 L 101.5 40.2 L 93.2 48.4 L 91.2 50.5 L 90.4 52.5 L 90.3 55.1 L 91.0 59.7 L 91.1 63.1 L 90.1 65.7 L 87.9 68.5 L 73.4 89.0 L 71.1 92.9 L 70.4 94.1 L 69.0 95.3 L 67.2 95.6 L 64.3 95.1 L 61.8 94.2 L 60.2 95.0 L 58.0 97.9 L 54.3 105.5 L 51.7 111.5 L 50.2 116.7 L 48.8 124.2 L 48.8 132.0 L 50.0 136.5 L 51.7 141.2 L 52.6 143.5 L 52.5 145.3 L 50.6 149.0 L 48.7 150.0 L 46.4 149.4 L 38.3 144.7 L 34.2 141.7 L 31.8 139.4 L 30.0 137.0 L 29.7 134.7 L 29.7 133.0 L 31.6 131.0 L 32.9 129.1 L 34.2 126.6 L 35.0 118.5 L 36.6 111.6 L 37.7 106.4 L 41.6 98.2 L 53.6 76.5 L 57.7 69.8 L 62.6 63.0 L 69.8 53.4 L 79.9 41.4 L 87.1 34.2 L 92.9 29.0 L 99.2 23.9 L 104.2 21.0 L 109.0 18.6 L 111.8 17.0 L 114.0 15.4 L 116.8 12.3 L 118.6 10.5 L 120.2 10.0 L 122.4 10.8 L 126.9 13.5 L 130.3 16.7 L 135.3 20.6 L 142.3 26.0 L 148.8 30.5 L 166.9 40.4 L 176.9 46.1 L 185.2 52.1 L 190.5 56.6 L 195.7 59.0 L 212.1 64.9 L 218.9 67.7 L 227.6 73.2 L 234.4 78.3 L 241.0 83.0 L 245.3 85.1 L 251.6 86.5 L 258.4 86.4 L 263.3 85.3 L 267.2 83.1 L 270.3 79.7 L 272.8 76.1 L 275.0 71.5 L 276.6 66.8 L 276.0 62.3 L 275.8 57.6 L 275.7 55.4 L 275.7 53.3 L 277.1 49.6 Z",
        "start": [277.1, 49.6],
        "temperature": (60, 80),
        "extremes": {"Thunderstorm": 6, "Downpour": 4, "Heatwave": 4, "Fog": 2},
    },
    {
        "id": "silverstone",
        "km": 5.891,
        "lap": 91.0,
        "coords": [52.079, -1.017],
        "photo": "images/tracks/silverstone.jpg",
        "short": "Silverstone",
        "series": "Formula 1",
        "direction": "with",
        "name": "Silverstone Circuit",
        "location": "Silverstone, England",
        "outline": "M 264.6 28.6 L 280.3 41.8 L 282.7 44.5 L 284.0 47.1 L 284.4 49.2 L 284.2 52.5 L 283.1 55.5 L 281.4 58.8 L 278.1 64.3 L 275.0 69.6 L 271.0 75.0 L 268.3 78.2 L 261.5 85.7 L 255.6 92.0 L 253.4 94.6 L 252.1 97.8 L 250.7 102.6 L 249.7 105.1 L 248.3 106.4 L 246.4 107.6 L 237.5 111.6 L 234.8 114.1 L 233.3 116.3 L 232.6 118.8 L 231.7 124.5 L 230.7 126.6 L 228.9 128.5 L 226.9 129.7 L 223.6 130.1 L 220.4 129.6 L 216.3 128.5 L 213.1 127.7 L 210.4 127.6 L 206.0 128.7 L 196.9 131.5 L 147.2 146.2 L 132.5 149.4 L 128.7 150.0 L 126.2 149.9 L 123.9 149.1 L 121.9 147.9 L 120.6 146.3 L 119.3 144.3 L 118.5 142.4 L 118.3 140.2 L 118.8 137.6 L 119.1 136.7 L 120.9 131.7 L 122.2 127.0 L 122.8 122.6 L 123.1 119.8 L 123.2 116.7 L 123.3 111.6 L 124.4 99.2 L 124.2 98.3 L 123.5 97.4 L 122.4 97.0 L 117.8 96.8 L 116.7 96.3 L 116.0 95.4 L 115.6 94.4 L 115.6 92.5 L 115.6 90.4 L 116.0 87.5 L 116.9 84.7 L 118.1 82.2 L 119.6 79.5 L 120.4 78.6 L 121.4 77.9 L 122.7 77.6 L 125.6 76.9 L 165.3 71.7 L 174.2 70.6 L 175.9 70.4 L 178.2 70.9 L 180.3 72.2 L 181.7 73.5 L 183.5 75.6 L 188.0 81.7 L 189.5 83.7 L 191.2 85.6 L 193.6 87.3 L 195.9 88.7 L 198.6 89.5 L 218.3 91.7 L 219.5 92.0 L 220.8 92.4 L 221.8 93.2 L 222.2 94.1 L 222.3 95.3 L 222.0 96.4 L 217.3 104.8 L 217.0 106.3 L 217.2 107.6 L 218.0 108.6 L 219.5 109.1 L 220.9 108.9 L 222.2 108.5 L 225.1 107.1 L 227.5 105.9 L 229.8 104.6 L 231.8 103.1 L 233.8 101.5 L 235.5 99.4 L 236.0 98.2 L 236.1 96.2 L 233.0 28.1 L 232.7 26.5 L 232.0 24.4 L 230.6 22.6 L 228.7 21.0 L 226.1 20.1 L 224.7 20.3 L 223.1 21.0 L 216.5 26.2 L 214.9 27.0 L 213.0 27.1 L 211.1 26.4 L 209.4 25.2 L 208.3 23.2 L 207.9 21.3 L 208.1 19.7 L 208.6 18.1 L 209.7 16.9 L 211.1 15.9 L 213.9 14.8 L 227.6 10.3 L 230.8 10.0 L 233.7 10.0 L 237.6 10.3 L 240.4 10.8 L 243.4 12.0 L 245.9 13.3 L 250.3 16.7 L 264.6 28.6 Z",
        "start": [264.6, 28.6],
        "temperature": (54, 77),
        "extremes": {"Downpour": 6, "Fog": 6, "Hail": 4, "Snow": 4, "Blizzard": 1},
    },
    {
        "id": "spa",
        "km": 7.004,
        "lap": 108.0,
        "coords": [50.437, 5.971],
        "photo": "images/tracks/spa.jpg",
        "short": "Spa",
        "series": "Formula 1",
        "direction": "with",
        "name": "Circuit de Spa-Francorchamps",
        "location": "Stavelot, Belgium",
        "outline": "M 131.6 24.4 L 111.9 19.1 L 111.3 18.6 L 111.1 17.8 L 111.5 16.9 L 112.5 16.4 L 116.0 15.2 L 124.5 12.2 L 128.9 11.2 L 133.9 10.4 L 138.6 10.0 L 142.8 10.2 L 166.8 12.3 L 168.3 12.2 L 170.4 11.7 L 174.3 10.9 L 176.3 10.9 L 178.6 11.4 L 180.4 12.1 L 182.2 13.2 L 185.1 15.5 L 186.2 16.2 L 187.4 16.8 L 189.1 17.3 L 203.2 20.5 L 212.1 22.5 L 215.1 23.6 L 217.2 24.6 L 220.4 26.3 L 239.7 37.0 L 269.1 53.2 L 276.2 57.2 L 277.1 58.0 L 278.0 59.2 L 278.2 60.5 L 278.1 61.9 L 277.7 63.4 L 277.6 64.6 L 277.9 65.6 L 278.6 66.9 L 279.6 67.9 L 286.9 72.5 L 287.9 73.5 L 288.6 74.6 L 288.9 76.4 L 288.7 77.9 L 284.1 103.4 L 283.5 104.7 L 282.6 105.7 L 281.3 106.4 L 279.9 106.6 L 278.5 106.4 L 277.4 105.7 L 276.4 104.9 L 275.8 103.7 L 275.4 102.3 L 275.6 100.9 L 278.1 90.3 L 278.1 88.8 L 277.8 87.7 L 277.1 86.7 L 275.9 85.7 L 265.2 80.4 L 261.1 78.0 L 249.1 69.9 L 242.3 65.0 L 241.1 64.3 L 239.6 63.7 L 238.1 63.4 L 236.2 63.5 L 234.5 63.8 L 232.9 64.5 L 231.4 65.6 L 227.2 69.2 L 225.9 70.9 L 224.9 72.7 L 224.1 74.7 L 223.7 76.6 L 223.6 79.1 L 224.0 81.2 L 224.9 83.8 L 230.4 96.9 L 235.4 108.5 L 236.0 110.5 L 236.0 112.3 L 235.5 114.1 L 234.7 115.6 L 233.6 116.7 L 232.3 117.5 L 231.0 118.0 L 228.4 118.6 L 227.0 119.2 L 225.6 120.2 L 224.5 121.5 L 223.8 123.0 L 223.5 124.6 L 223.6 126.0 L 223.9 127.7 L 227.4 143.4 L 227.3 144.6 L 227.0 145.7 L 226.3 146.8 L 225.2 147.8 L 224.0 148.2 L 216.8 149.4 L 212.6 150.0 L 211.2 149.8 L 209.6 149.5 L 208.3 148.9 L 207.0 148.1 L 205.8 147.0 L 204.6 145.5 L 203.9 143.9 L 203.0 141.9 L 201.5 138.8 L 200.4 134.8 L 199.8 131.1 L 199.5 126.0 L 199.6 118.2 L 200.1 114.0 L 200.9 110.9 L 205.8 95.4 L 206.3 93.0 L 206.6 90.5 L 206.7 88.0 L 206.5 85.5 L 206.1 83.1 L 205.0 79.2 L 203.7 75.6 L 200.5 67.5 L 199.8 65.8 L 198.7 64.2 L 197.1 62.5 L 195.4 61.3 L 190.0 58.9 L 184.1 56.3 L 176.8 53.0 L 174.3 51.5 L 171.5 49.6 L 169.0 47.7 L 167.0 46.1 L 157.8 38.1 L 157.4 37.4 L 157.3 36.7 L 157.7 36.0 L 158.7 35.2 L 159.7 34.3 L 160.2 33.5 L 160.1 32.7 L 159.7 32.0 L 158.8 31.6 L 150.2 29.5 L 131.6 24.4 Z",
        "start": [131.6, 24.4],
        "temperature": (50, 75),
        "extremes": {"Downpour": 8, "Thunderstorm": 4, "Fog": 6, "Hail": 4, "Snow": 4},
    },
    {
        "id": "monza",
        "km": 5.793,
        "lap": 83.0,
        "coords": [45.616, 9.281],
        "photo": "images/tracks/monza.jpg",
        "short": "Monza",
        "series": "Formula 1",
        "direction": "with",
        "name": "Autodromo Nazionale Monza",
        "location": "Monza, Italy",
        "outline": "M 133.2 80.5 L 167.7 51.3 L 182.3 39.2 L 183.0 38.8 L 183.7 38.9 L 184.2 39.3 L 184.7 39.9 L 185.2 40.5 L 185.8 41.0 L 186.4 41.1 L 187.1 40.9 L 187.5 40.7 L 187.9 40.3 L 193.2 31.1 L 195.0 28.8 L 196.6 26.9 L 198.7 25.1 L 208.9 16.4 L 210.8 15.1 L 212.5 14.0 L 214.6 12.9 L 217.0 11.9 L 219.4 11.1 L 222.4 10.4 L 225.1 10.1 L 228.4 10.0 L 231.7 10.2 L 235.0 10.8 L 238.3 11.7 L 241.8 12.8 L 245.0 14.4 L 248.3 16.2 L 251.8 18.7 L 255.1 21.4 L 267.8 32.1 L 283.0 45.6 L 283.9 46.4 L 284.6 46.6 L 285.4 46.6 L 287.5 45.4 L 288.2 45.1 L 288.8 45.1 L 289.6 45.5 L 291.9 47.1 L 294.5 48.8 L 298.5 50.8 L 316.4 59.7 L 317.8 60.6 L 318.9 61.7 L 319.8 63.0 L 320.2 64.0 L 320.5 65.2 L 320.7 66.3 L 320.7 68.1 L 320.4 69.3 L 319.8 70.6 L 319.0 71.7 L 313.2 78.7 L 303.4 90.7 L 302.4 91.6 L 301.6 92.1 L 300.8 92.4 L 300.0 92.3 L 298.6 92.0 L 285.1 88.0 L 273.9 84.9 L 267.0 82.9 L 263.6 82.0 L 259.5 81.2 L 256.4 80.8 L 253.6 80.6 L 239.1 79.5 L 228.6 79.0 L 206.6 77.6 L 193.4 76.8 L 191.5 76.8 L 190.5 77.0 L 189.8 77.6 L 189.0 78.3 L 187.7 80.2 L 186.8 81.2 L 185.5 82.4 L 184.7 83.0 L 183.6 83.7 L 182.1 84.3 L 180.4 84.7 L 178.4 84.8 L 176.4 84.7 L 174.9 84.5 L 173.9 84.5 L 172.9 84.9 L 171.3 85.9 L 164.7 91.0 L 157.7 96.5 L 95.7 146.9 L 93.5 148.7 L 92.3 149.4 L 90.9 149.9 L 89.4 150.0 L 88.0 150.0 L 86.2 149.6 L 84.6 148.9 L 83.1 147.8 L 82.0 146.5 L 81.2 145.3 L 80.4 143.6 L 79.8 141.8 L 79.5 140.3 L 79.3 138.4 L 79.4 136.0 L 79.7 134.0 L 80.2 132.0 L 81.1 129.9 L 82.1 127.7 L 83.4 125.6 L 84.6 123.9 L 86.5 121.5 L 88.7 119.3 L 90.7 117.2 L 94.7 113.0 L 98.2 109.4 L 102.2 105.6 L 107.7 100.9 L 125.5 86.5 L 133.2 80.5 Z",
        "start": [133.2, 80.5],
        "temperature": (64, 88),
        "extremes": {"Fog": 8, "Thunderstorm": 6, "Heatwave": 4, "Hail": 3},
    },
    {
        "id": "suzuka",
        "km": 5.807,
        "lap": 94.0,
        "coords": [34.843, 136.541],
        "photo": "images/tracks/suzuka.jpg",
        "short": "Suzuka",
        "series": "Formula 1",
        "direction": "with",
        "name": "Suzuka International Racing Course",
        "location": "Suzuka, Japan",
        "outline": "M 326.3 65.1 L 352.6 87.4 L 383.5 114.0 L 386.4 116.9 L 388.3 120.1 L 389.5 123.1 L 390.0 126.1 L 390.0 128.5 L 388.7 138.2 L 387.7 140.8 L 385.9 143.0 L 384.4 144.3 L 381.4 145.6 L 378.6 146.0 L 375.3 145.5 L 372.0 143.7 L 368.3 139.8 L 349.3 119.5 L 346.0 117.6 L 343.5 117.2 L 339.7 117.2 L 331.9 118.5 L 327.8 118.1 L 324.7 116.6 L 322.2 114.5 L 320.8 112.2 L 315.0 99.5 L 312.9 96.4 L 310.1 93.9 L 307.0 92.4 L 303.3 91.4 L 299.7 91.4 L 290.7 92.8 L 286.4 92.8 L 283.3 91.9 L 280.0 90.1 L 277.2 87.4 L 275.3 84.4 L 274.2 81.4 L 273.7 78.5 L 273.8 75.9 L 276.1 63.0 L 276.4 60.5 L 275.9 57.2 L 275.1 55.2 L 273.3 52.3 L 271.1 50.0 L 267.4 48.2 L 263.0 46.7 L 257.8 45.1 L 253.2 44.2 L 249.9 43.9 L 245.4 43.9 L 240.4 44.7 L 236.4 45.6 L 233.3 47.0 L 230.8 48.6 L 227.0 51.1 L 223.0 54.4 L 218.7 59.4 L 215.6 64.2 L 202.6 87.2 L 201.9 88.5 L 199.4 89.6 L 175.6 96.0 L 174.1 96.1 L 172.2 95.2 L 171.2 93.5 L 170.6 91.9 L 164.3 77.5 L 154.4 50.0 L 152.5 45.0 L 151.9 42.4 L 151.6 39.6 L 151.7 36.7 L 152.3 33.6 L 153.0 30.5 L 155.3 20.9 L 155.5 19.4 L 155.0 18.2 L 154.0 17.2 L 152.6 16.6 L 151.1 16.3 L 149.7 16.7 L 148.3 18.1 L 147.3 20.2 L 143.4 31.0 L 140.0 39.2 L 137.8 44.2 L 135.8 47.5 L 134.0 49.7 L 130.8 53.3 L 127.3 56.0 L 123.5 58.0 L 116.6 60.2 L 109.9 61.7 L 104.8 62.2 L 98.6 62.0 L 91.7 61.3 L 83.8 59.8 L 78.8 58.5 L 74.3 56.7 L 70.0 54.6 L 65.4 51.7 L 60.5 47.9 L 57.1 44.4 L 53.9 40.5 L 45.0 25.5 L 40.6 19.1 L 38.4 16.5 L 35.8 14.8 L 32.7 14.0 L 29.1 14.0 L 24.9 14.8 L 21.2 16.1 L 17.5 17.6 L 14.1 19.7 L 11.5 22.6 L 10.2 25.8 L 10.0 28.8 L 10.8 32.3 L 12.1 34.9 L 13.8 37.3 L 16.3 39.2 L 21.0 42.3 L 26.8 45.6 L 32.5 49.1 L 39.6 52.7 L 47.6 56.4 L 55.8 59.7 L 64.6 62.1 L 72.6 64.6 L 80.7 66.1 L 93.7 68.2 L 108.0 71.1 L 125.3 73.9 L 142.4 76.2 L 154.3 78.1 L 169.7 81.0 L 173.2 81.3 L 176.5 80.8 L 179.8 79.5 L 183.1 78.0 L 188.7 74.6 L 193.9 70.8 L 198.1 67.0 L 202.3 62.4 L 209.9 52.2 L 220.3 38.4 L 223.3 34.9 L 225.5 32.7 L 227.5 30.8 L 228.9 29.6 L 229.7 29.3 L 231.0 29.6 L 234.2 31.6 L 236.6 33.0 L 238.3 33.2 L 239.8 32.6 L 241.4 31.1 L 244.0 27.8 L 246.9 24.8 L 250.4 22.5 L 255.0 21.3 L 259.3 20.8 L 264.0 20.9 L 268.9 21.9 L 273.1 23.0 L 278.5 25.5 L 283.6 28.8 L 288.9 33.0 L 326.3 65.1 Z",
        "start": [326.3, 65.1],
        "temperature": (58, 80),
        "extremes": {"Typhoon": 7, "Downpour": 5, "Thunderstorm": 4, "Snow": 2},
    },
    {
        "id": "interlagos",
        "km": 4.309,
        "lap": 73.0,
        "coords": [-23.704, -46.7],
        "photo": "images/tracks/interlagos.jpg",
        "short": "Interlagos",
        "series": "Formula 1",
        "direction": "with",
        "name": "Autódromo José Carlos Pace",
        "location": "São Paulo, Brazil",
        "outline": "M 151.0 79.2 L 132.4 110.8 L 130.4 114.1 L 129.6 116.4 L 128.8 120.2 L 128.9 121.7 L 129.6 123.3 L 130.8 124.4 L 132.3 125.4 L 133.3 125.7 L 137.2 125.9 L 141.3 125.7 L 142.7 125.9 L 144.0 126.5 L 145.1 127.5 L 146.1 129.5 L 147.3 134.5 L 148.8 138.1 L 150.2 140.4 L 151.7 142.3 L 153.1 144.0 L 155.7 146.0 L 157.8 147.3 L 160.7 148.7 L 163.9 149.6 L 167.5 150.0 L 170.8 149.9 L 173.9 149.4 L 176.5 148.6 L 179.2 147.5 L 192.5 140.4 L 198.9 136.6 L 209.8 130.1 L 223.6 121.8 L 246.6 108.4 L 254.8 103.6 L 260.6 100.2 L 263.3 98.6 L 264.9 97.5 L 266.0 96.1 L 266.6 94.9 L 266.9 93.2 L 266.5 91.1 L 265.7 89.0 L 264.1 86.5 L 259.1 79.1 L 256.9 76.4 L 255.3 75.0 L 253.2 73.4 L 250.9 72.2 L 248.5 71.5 L 246.1 70.9 L 243.5 70.7 L 240.5 70.8 L 236.1 71.3 L 221.3 73.6 L 212.3 75.1 L 204.6 76.4 L 196.6 77.5 L 192.3 78.2 L 188.9 78.7 L 186.9 78.8 L 185.1 78.4 L 183.0 77.4 L 181.1 75.9 L 178.6 73.3 L 177.1 71.3 L 176.2 69.5 L 175.6 67.8 L 174.6 64.5 L 174.5 62.6 L 174.7 61.0 L 175.4 59.0 L 176.6 56.7 L 178.6 53.5 L 180.5 50.5 L 184.3 45.4 L 186.0 43.4 L 187.8 41.6 L 189.7 40.6 L 191.1 40.6 L 191.9 40.9 L 192.7 41.3 L 193.6 42.0 L 194.3 43.1 L 194.9 44.4 L 195.5 48.9 L 195.9 50.5 L 196.3 51.6 L 197.0 52.6 L 197.7 53.5 L 198.7 54.2 L 200.3 55.0 L 202.8 55.2 L 204.8 54.8 L 206.4 54.0 L 207.6 53.0 L 208.7 51.5 L 209.2 50.1 L 209.7 47.4 L 209.7 45.4 L 209.6 38.6 L 209.9 34.8 L 210.5 31.7 L 212.0 28.4 L 214.4 24.7 L 215.9 22.6 L 217.4 20.8 L 218.8 19.5 L 220.3 19.1 L 221.3 19.0 L 222.2 19.5 L 222.9 19.9 L 223.6 20.8 L 224.1 22.0 L 223.5 31.1 L 223.1 38.7 L 223.2 39.9 L 223.6 42.2 L 224.3 44.0 L 225.1 45.3 L 226.1 46.8 L 227.2 48.1 L 228.5 49.5 L 231.0 51.3 L 233.1 52.4 L 235.9 53.2 L 239.0 53.5 L 241.3 53.2 L 243.8 52.8 L 251.0 51.2 L 259.3 49.1 L 268.5 46.9 L 269.4 46.5 L 270.2 45.8 L 270.8 44.8 L 271.2 43.5 L 271.1 42.0 L 270.3 39.2 L 268.6 35.6 L 265.2 28.1 L 264.4 26.8 L 263.3 25.2 L 260.3 22.8 L 257.5 20.8 L 251.1 16.7 L 248.8 15.6 L 243.9 13.6 L 241.5 12.6 L 235.2 10.8 L 232.5 10.2 L 229.9 10.1 L 227.2 10.0 L 224.8 10.2 L 222.2 10.8 L 219.3 11.8 L 216.4 13.2 L 210.8 16.4 L 204.1 20.7 L 198.1 25.0 L 191.1 29.1 L 186.0 32.3 L 182.3 34.3 L 180.0 36.2 L 177.1 38.9 L 173.8 42.5 L 171.7 45.4 L 169.4 48.9 L 166.3 54.2 L 156.0 70.8 L 151.0 79.2 Z",
        "start": [151.0, 79.2],
        "temperature": (62, 86),
        "extremes": {"Thunderstorm": 9, "Downpour": 6, "Heatwave": 3},
    },
    {
        "id": "nurburgring",
        "km": 5.148,
        "lap": 89.0,
        "coords": [50.336, 6.948],
        "photo": "images/tracks/nurburgring.jpg",
        "short": "Nürburgring",
        "series": "Formula 1",
        "direction": "with",
        "name": "Nürburgring",
        "location": "Nürburg, Germany",
        "outline": "M 333.2 90.2 L 252.1 91.0 L 235.6 90.9 L 228.5 89.9 L 221.6 88.9 L 206.9 86.2 L 204.9 84.6 L 204.3 82.8 L 205.2 80.8 L 207.7 79.1 L 213.5 75.7 L 219.4 73.7 L 230.2 70.5 L 232.1 69.2 L 234.1 67.0 L 235.7 64.0 L 236.3 60.3 L 236.1 57.3 L 235.1 54.4 L 233.4 51.8 L 231.8 50.3 L 221.2 42.5 L 215.9 39.4 L 210.9 36.9 L 206.5 35.8 L 203.6 35.7 L 201.6 36.5 L 199.4 38.6 L 197.8 41.1 L 197.8 44.7 L 199.6 47.9 L 204.2 52.1 L 206.6 54.6 L 207.3 56.7 L 207.1 59.6 L 205.6 61.7 L 200.8 65.8 L 193.4 71.6 L 180.8 80.5 L 174.3 84.9 L 168.7 88.7 L 164.7 91.0 L 150.2 98.3 L 136.4 105.6 L 132.1 107.8 L 130.2 109.3 L 128.6 110.7 L 127.0 113.2 L 126.0 115.7 L 125.3 118.6 L 125.4 121.7 L 125.8 123.6 L 128.3 130.8 L 131.5 139.3 L 131.9 142.2 L 131.3 144.6 L 130.5 146.3 L 129.0 147.9 L 128.0 148.6 L 125.5 150.0 L 121.9 149.9 L 110.8 146.5 L 95.8 142.4 L 88.3 140.8 L 80.5 139.5 L 67.0 138.8 L 59.5 138.8 L 51.8 139.6 L 44.0 140.6 L 36.5 142.1 L 21.5 145.9 L 17.9 146.0 L 15.2 144.7 L 13.4 143.0 L 12.1 140.5 L 11.7 137.7 L 12.2 135.0 L 13.7 132.7 L 15.6 130.8 L 18.2 129.7 L 24.1 129.7 L 71.5 129.7 L 77.1 129.7 L 79.8 129.1 L 83.0 127.9 L 86.3 125.9 L 90.0 122.6 L 92.6 118.9 L 95.8 112.3 L 97.9 109.4 L 102.1 105.3 L 106.2 102.6 L 149.2 80.5 L 167.9 70.8 L 175.0 66.8 L 176.6 64.7 L 177.6 61.4 L 177.7 59.6 L 177.2 58.0 L 167.3 32.1 L 167.0 28.3 L 167.6 25.4 L 169.1 22.7 L 171.8 19.7 L 174.2 18.2 L 177.3 17.2 L 182.9 16.5 L 216.6 13.3 L 250.0 10.0 L 253.0 10.3 L 256.6 10.9 L 260.7 12.4 L 274.7 20.1 L 335.2 55.5 L 336.4 55.5 L 337.4 54.6 L 338.5 52.6 L 339.9 50.4 L 341.6 49.4 L 344.8 50.2 L 356.7 54.6 L 363.2 58.3 L 384.6 71.6 L 387.1 74.1 L 388.3 77.6 L 388.1 81.2 L 387.3 83.8 L 386.0 85.7 L 383.5 88.1 L 380.4 89.7 L 334.0 90.2 L 334.0 90.2 L 333.2 90.2 Z",
        "start": [333.2, 90.2],
        "temperature": (48, 72),
        "extremes": {"Fog": 7, "Snow": 6, "Blizzard": 3, "Hail": 4, "Downpour": 4},
    },
    {
        "id": "cota",
        "km": 5.513,
        "lap": 99.0,
        "coords": [30.133, -97.641],
        "photo": "images/tracks/cota.jpg",
        "short": "Austin",
        "series": "Formula 1",
        "direction": "with",
        "name": "Circuit of the Americas",
        "location": "Austin, Texas",
        "outline": "M 58.2 94.7 L 76.3 131.1 L 81.6 140.3 L 86.1 146.9 L 87.9 149.0 L 88.6 149.7 L 89.7 150.0 L 90.8 149.9 L 91.9 149.2 L 92.6 148.5 L 92.9 147.5 L 95.1 126.6 L 96.2 116.9 L 96.9 114.2 L 97.8 111.9 L 99.1 109.4 L 100.7 107.2 L 103.0 104.6 L 105.6 102.7 L 108.1 101.1 L 111.3 99.7 L 114.4 99.1 L 118.4 98.7 L 140.0 96.1 L 148.9 95.0 L 151.0 94.2 L 153.1 93.0 L 154.9 92.1 L 156.7 90.5 L 158.2 89.1 L 162.4 84.9 L 164.3 83.8 L 166.7 82.6 L 169.3 82.2 L 171.3 82.1 L 176.0 82.4 L 179.8 82.3 L 182.2 81.8 L 183.9 80.9 L 185.8 79.6 L 187.2 77.5 L 189.6 74.1 L 191.0 71.8 L 192.8 69.5 L 194.5 67.9 L 196.3 66.5 L 198.5 65.3 L 200.6 64.3 L 203.6 63.5 L 206.8 62.8 L 210.0 62.6 L 213.4 62.7 L 216.0 63.2 L 218.0 64.1 L 219.6 64.9 L 221.8 66.9 L 234.8 82.1 L 236.1 83.5 L 237.8 84.3 L 239.3 84.3 L 243.5 83.9 L 248.8 82.6 L 252.9 81.0 L 257.5 78.6 L 260.7 77.1 L 263.3 76.5 L 265.8 76.6 L 267.6 76.9 L 269.8 78.0 L 272.1 79.9 L 273.6 81.9 L 274.4 84.3 L 274.8 85.8 L 275.0 87.6 L 275.1 89.5 L 275.7 91.3 L 276.9 92.5 L 278.2 93.2 L 311.0 100.4 L 313.2 100.7 L 314.7 100.6 L 316.0 100.2 L 343.2 87.2 L 367.1 75.8 L 376.5 71.0 L 380.9 67.8 L 381.6 66.8 L 381.8 65.6 L 381.3 64.7 L 380.8 63.7 L 379.9 62.9 L 378.8 62.5 L 377.1 62.2 L 340.6 57.5 L 315.5 53.4 L 288.3 48.0 L 256.4 40.2 L 236.7 34.7 L 218.7 29.3 L 166.3 11.6 L 160.3 10.0 L 159.4 10.1 L 158.7 10.9 L 158.4 11.7 L 158.7 13.0 L 160.2 18.2 L 164.3 39.0 L 165.5 49.4 L 165.3 50.7 L 164.2 52.3 L 162.9 53.2 L 161.2 53.5 L 160.0 53.3 L 157.7 52.6 L 148.9 47.5 L 148.2 46.6 L 147.7 45.5 L 147.4 44.3 L 147.2 42.7 L 147.8 36.7 L 147.9 34.3 L 147.5 31.8 L 144.3 22.8 L 143.7 21.6 L 142.9 20.7 L 141.9 20.0 L 136.2 16.7 L 134.9 16.2 L 134.0 16.3 L 132.9 16.8 L 132.1 17.8 L 131.9 19.3 L 134.2 44.5 L 134.8 55.4 L 134.0 58.0 L 132.8 60.3 L 131.6 62.1 L 130.2 63.7 L 127.2 66.7 L 123.6 69.8 L 121.7 70.8 L 119.0 71.3 L 116.2 71.4 L 104.8 71.3 L 102.7 70.9 L 100.7 70.1 L 97.4 68.2 L 94.3 66.2 L 91.6 63.7 L 88.8 60.7 L 86.5 57.4 L 85.2 54.9 L 84.9 51.9 L 81.2 31.7 L 77.7 17.1 L 77.1 15.5 L 76.0 14.3 L 74.5 13.2 L 73.0 12.6 L 70.6 12.2 L 67.8 11.8 L 65.3 11.7 L 23.3 10.7 L 20.7 11.1 L 19.3 12.1 L 18.3 13.2 L 18.2 14.4 L 18.6 15.7 L 19.1 17.1 L 30.5 40.3 L 58.2 94.7 Z",
        "start": [58.2, 94.7],
        "temperature": (62, 92),
        "extremes": {"Thunderstorm": 6, "Hail": 5, "Heatwave": 6, "Fog": 2},
    },
    {
        "id": "singapore",
        "km": 4.94,
        "lap": 98.0,
        "coords": [1.291, 103.864],
        "photo": "images/tracks/singapore.jpg",
        "short": "Singapore",
        "series": "Formula 1",
        "direction": "against",
        "name": "Marina Bay Street Circuit",
        "night": True,
        "location": "Singapore",
        "outline": "M 335.2 87.7 L 329.6 130.2 L 328.7 135.6 L 327.5 138.1 L 325.4 140.0 L 316.0 148.4 L 314.4 149.7 L 313.0 150.0 L 311.3 149.8 L 307.7 148.6 L 291.1 143.2 L 265.9 133.4 L 262.8 131.7 L 261.1 129.9 L 259.9 127.6 L 259.5 123.7 L 260.3 120.1 L 260.9 118.0 L 260.5 116.8 L 257.0 115.5 L 253.2 114.5 L 234.4 108.2 L 181.2 90.9 L 174.8 88.4 L 170.6 85.9 L 166.5 82.3 L 151.9 60.4 L 145.6 51.2 L 144.5 49.7 L 142.6 48.9 L 140.1 48.7 L 137.9 49.4 L 136.4 50.2 L 130.1 59.9 L 126.2 67.3 L 115.2 89.9 L 92.9 135.5 L 92.1 136.4 L 91.2 137.1 L 89.6 137.7 L 87.9 137.6 L 86.1 137.0 L 85.3 136.5 L 83.8 133.1 L 82.4 129.3 L 81.8 125.4 L 80.5 123.1 L 73.9 114.3 L 70.8 109.3 L 68.9 106.1 L 67.9 103.5 L 67.8 97.6 L 68.7 95.1 L 69.7 93.2 L 71.4 91.3 L 71.2 89.7 L 69.3 88.4 L 65.8 86.0 L 63.0 83.0 L 59.7 79.1 L 57.3 75.5 L 56.8 72.8 L 57.2 69.4 L 57.8 66.5 L 62.5 61.9 L 81.5 42.3 L 106.0 17.0 L 110.4 12.4 L 113.9 10.6 L 115.2 10.0 L 119.2 10.3 L 122.0 13.2 L 125.4 17.3 L 137.9 40.1 L 139.3 41.4 L 140.6 41.4 L 142.4 39.4 L 152.9 27.9 L 166.2 14.8 L 168.5 12.8 L 170.3 12.6 L 172.9 14.7 L 174.3 16.1 L 215.4 57.4 L 222.6 62.6 L 227.8 65.1 L 295.4 87.5 L 298.2 87.7 L 302.1 87.0 L 305.5 85.8 L 308.2 82.9 L 309.6 79.9 L 311.1 72.2 L 311.8 61.4 L 310.3 43.3 L 309.6 39.3 L 309.3 36.1 L 309.7 32.4 L 310.9 27.8 L 314.6 17.9 L 317.5 14.3 L 320.5 12.6 L 322.6 12.9 L 324.3 13.9 L 325.7 16.8 L 326.4 18.5 L 327.0 20.2 L 328.5 22.3 L 332.3 25.6 L 335.6 27.6 L 340.3 28.4 L 342.4 30.0 L 343.2 32.0 L 343.2 34.8 L 339.0 57.9 L 335.2 87.7 Z",
        "start": [335.2, 87.7],
        "temperature": (78, 92),
        "extremes": {"Thunderstorm": 10, "Downpour": 7, "Typhoon": 3, "Heatwave": 4},
    },
    {
        "id": "lasvegas",
        "km": 6.201,
        "lap": 96.0,
        "coords": [36.115, -115.173],
        "photo": "images/tracks/lasvegas.jpg",
        "short": "Las Vegas",
        "series": "Formula 1",
        "direction": "with",
        "name": "Las Vegas Strip Circuit",
        "night": True,
        "location": "Las Vegas, Nevada",
        "outline": "M 234.9 134.3 L 238.9 129.9 L 239.7 128.9 L 240.3 127.9 L 240.5 126.7 L 240.0 125.6 L 239.2 125.0 L 237.7 124.4 L 236.3 124.2 L 234.9 124.2 L 233.6 124.6 L 230.8 126.3 L 228.2 128.9 L 227.2 129.5 L 225.1 130.0 L 223.9 130.0 L 221.8 129.3 L 220.6 128.6 L 219.5 127.7 L 217.7 125.2 L 217.0 123.2 L 216.5 61.7 L 216.8 60.8 L 217.6 60.3 L 230.2 60.5 L 234.0 60.5 L 236.0 60.1 L 236.8 59.4 L 239.1 57.2 L 240.1 55.8 L 240.9 54.2 L 241.4 52.9 L 241.7 51.1 L 242.0 49.1 L 241.9 47.8 L 241.2 47.4 L 239.4 47.2 L 238.7 46.8 L 238.2 45.9 L 238.0 44.6 L 238.1 43.6 L 239.9 40.6 L 240.2 39.7 L 240.9 38.3 L 240.6 36.8 L 239.2 35.9 L 236.5 35.6 L 216.4 35.1 L 209.0 34.0 L 206.5 32.8 L 203.8 30.0 L 201.5 25.4 L 197.9 17.0 L 195.7 14.6 L 193.3 13.0 L 190.9 12.1 L 187.1 10.9 L 182.8 10.0 L 182.2 10.1 L 181.7 10.6 L 181.2 12.0 L 180.8 13.0 L 176.4 21.7 L 173.6 26.9 L 172.2 29.5 L 170.7 32.0 L 168.1 36.4 L 165.5 42.4 L 164.1 46.9 L 162.6 52.1 L 161.6 55.8 L 160.8 59.5 L 160.2 63.2 L 159.6 68.7 L 159.4 71.9 L 159.2 75.7 L 159.3 86.0 L 159.4 91.9 L 159.4 96.3 L 158.5 119.7 L 158.3 131.7 L 158.3 137.6 L 158.0 144.8 L 158.4 145.4 L 159.0 145.6 L 160.3 145.6 L 161.3 146.0 L 163.5 148.2 L 165.4 149.3 L 168.0 149.8 L 179.1 150.0 L 193.6 149.8 L 205.6 149.9 L 211.5 149.8 L 216.3 149.1 L 221.3 148.2 L 222.6 147.6 L 223.6 146.9 L 224.5 146.1 L 234.9 134.3 Z",
        "start": [234.9, 134.3],
        "temperature": (45, 72),
        "extremes": {"Sandstorm": 6, "Heatwave": 4, "Thunderstorm": 3, "Snow": 1},
    },
    {
        "id": "baku",
        "km": 6.003,
        "lap": 105.0,
        "coords": [40.373, 49.853],
        "photo": "images/tracks/baku.jpg",
        "short": "Baku",
        "series": "Formula 1",
        "direction": "with",
        "name": "Baku City Circuit",
        "location": "Baku, Azerbaijan",
        "outline": "M 358.1 80.5 L 385.1 81.3 L 386.7 80.9 L 388.1 79.9 L 388.9 78.6 L 389.4 76.5 L 389.4 61.0 L 389.6 44.0 L 390.0 26.5 L 389.3 25.3 L 388.0 24.5 L 362.5 23.0 L 331.5 21.0 L 288.1 20.4 L 250.6 20.1 L 247.2 20.4 L 245.2 23.4 L 243.6 56.8 L 242.6 58.6 L 233.1 58.6 L 214.5 58.0 L 201.0 59.4 L 193.2 60.4 L 189.1 62.4 L 187.6 65.7 L 187.3 70.5 L 185.9 72.1 L 183.0 73.1 L 155.7 79.1 L 136.5 83.4 L 128.5 85.0 L 125.8 85.6 L 123.9 84.8 L 123.2 82.2 L 125.8 56.5 L 126.2 52.4 L 125.1 51.4 L 122.9 51.1 L 121.1 48.5 L 119.5 46.6 L 115.6 45.1 L 113.5 43.7 L 112.8 42.3 L 113.3 39.8 L 113.9 34.7 L 113.4 31.9 L 111.1 31.1 L 100.7 30.1 L 91.2 29.7 L 69.5 29.7 L 52.8 31.5 L 48.4 32.5 L 44.7 35.3 L 35.8 45.5 L 25.0 57.9 L 23.6 60.6 L 11.5 91.0 L 10.0 93.7 L 10.0 95.6 L 32.7 125.3 L 36.8 130.2 L 41.3 135.9 L 44.5 139.4 L 46.8 139.9 L 50.2 137.9 L 57.4 132.5 L 65.3 126.5 L 72.8 120.8 L 74.5 119.9 L 105.5 110.3 L 109.9 108.8 L 113.8 105.3 L 123.2 91.6 L 125.4 88.7 L 128.4 87.0 L 133.4 85.9 L 173.7 76.9 L 180.9 75.5 L 185.1 75.1 L 196.9 75.2 L 222.1 76.0 L 246.4 76.6 L 270.4 77.4 L 289.0 78.0 L 330.8 79.4 L 358.1 80.5 Z",
        "start": [358.1, 80.5],
        "temperature": (60, 85),
        "extremes": {"Sandstorm": 6, "Thunderstorm": 3, "Heatwave": 4, "Fog": 2},
    },
    {
        "id": "zandvoort",
        "km": 4.259,
        "lap": 74.0,
        "coords": [52.389, 4.541],
        "photo": "images/tracks/zandvoort.jpg",
        "short": "Zandvoort",
        "series": "Formula 1",
        "direction": "with",
        "name": "Circuit Zandvoort",
        "location": "Zandvoort, Netherlands",
        "outline": "M 137.9 74.0 L 156.3 29.5 L 163.3 13.1 L 164.9 11.3 L 167.1 10.3 L 169.4 10.0 L 171.6 10.5 L 173.6 11.8 L 175.0 13.6 L 175.8 15.8 L 175.9 18.2 L 173.8 22.9 L 168.0 37.1 L 166.1 43.7 L 165.3 50.6 L 165.8 57.1 L 165.1 59.7 L 163.7 61.5 L 160.8 63.8 L 157.8 65.1 L 149.2 68.4 L 147.0 70.0 L 146.4 72.5 L 146.4 74.7 L 147.2 76.9 L 148.9 78.5 L 151.0 79.4 L 154.1 79.3 L 169.7 74.3 L 177.0 73.0 L 183.2 72.7 L 188.8 73.2 L 194.0 74.0 L 197.7 75.2 L 203.8 76.5 L 209.5 77.0 L 213.5 76.1 L 218.3 74.9 L 224.1 72.0 L 230.8 67.5 L 235.4 65.4 L 239.5 64.2 L 244.9 63.6 L 249.2 63.7 L 266.9 64.8 L 271.0 65.7 L 274.8 67.6 L 277.5 69.9 L 279.3 72.4 L 281.0 75.2 L 281.8 78.4 L 282.1 81.9 L 281.8 85.2 L 280.8 88.7 L 278.7 92.4 L 270.5 103.5 L 267.5 108.5 L 260.7 123.2 L 257.4 124.3 L 253.4 124.8 L 249.5 124.6 L 245.0 123.8 L 240.3 122.2 L 235.2 119.8 L 230.2 116.2 L 227.1 112.8 L 226.5 110.7 L 227.0 108.5 L 228.9 105.7 L 231.7 103.9 L 235.8 102.4 L 242.7 101.3 L 249.3 99.7 L 255.4 97.3 L 258.8 95.0 L 260.1 92.1 L 260.2 89.0 L 259.1 85.9 L 256.3 83.1 L 253.8 82.3 L 240.7 80.7 L 227.5 80.7 L 213.5 82.4 L 201.6 85.4 L 194.2 87.7 L 186.1 90.7 L 178.4 94.0 L 172.1 97.7 L 169.8 98.7 L 168.1 98.4 L 166.6 96.3 L 164.9 93.1 L 162.7 91.7 L 159.7 91.6 L 156.9 93.0 L 155.4 95.0 L 154.7 97.2 L 155.4 101.7 L 161.7 138.8 L 161.9 141.3 L 161.2 143.8 L 160.0 145.9 L 159.0 147.3 L 156.3 149.1 L 153.4 149.8 L 141.2 150.0 L 138.7 149.9 L 135.1 149.3 L 131.3 148.1 L 128.2 146.7 L 124.1 143.4 L 121.4 139.9 L 119.6 136.8 L 118.3 132.7 L 117.9 129.0 L 118.2 123.1 L 119.4 118.9 L 137.0 76.2 L 137.9 74.0 Z",
        "start": [137.9, 74.0],
        "temperature": (55, 72),
        "extremes": {"Downpour": 6, "Fog": 5, "Sandstorm": 3, "Hail": 3},
    },
    # Made-up tracks, at real places
    {
        "id": "shuto",
        "km": 7.4,
        "lap": 118.0,
        "coords": [35.633, 139.788],
        "photo": "images/tracks/shuto.jpg",
        "short": "Shuto",
        "series": "Street",
        "direction": "with",
        "name": "Shuto Night Run",
        "night": True,
        "location": "Tokyo, Japan",
        "outline": "M 40 52 L 250 52 C 290 52 300 40 318 28 C 336 16 362 22 366 44 C 370 66 350 78 338 92 L 318 116 C 306 132 290 140 266 140 L 132 140 C 112 140 104 128 112 114 C 120 100 136 100 150 100 L 232 100 C 252 100 258 86 248 78 C 238 70 220 74 200 74 L 64 74 C 44 74 34 62 40 52 Z",
        "start": [150, 52],
        "temperature": (50, 82),
        "extremes": {"Typhoon": 7, "Downpour": 5, "Snow": 3, "Fog": 3},
    },
    {
        "id": "lofoten",
        "km": 5.1,
        "lap": 92.0,
        "coords": [68.234, 14.568],
        "photo": "images/tracks/lofoten.jpg",
        "short": "Lofoten",
        "series": "Road course",
        "direction": "with",
        "name": "Lofoten Fjord Ring",
        "location": "Lofoten, Norway",
        "outline": "M 60 112 C 52 70 96 36 140 48 C 172 56 186 86 216 82 C 250 78 252 36 294 30 C 340 24 372 58 360 96 C 350 128 318 132 290 124 C 262 116 248 134 222 142 C 180 154 150 130 120 136 C 90 142 66 136 60 112 Z",
        "start": [60, 112],
        "temperature": (38, 62),
        "extremes": {"Snow": 8, "Blizzard": 6, "Fog": 6, "Hail": 4, "Downpour": 3},
    },
    {
        "id": "dunesea",
        "km": 3.219,
        "lap": 38.0,
        "coords": [31.08, -4.013],
        "photo": "images/tracks/dunesea.jpg",
        "short": "Dune Sea",
        "series": "Oval",
        "direction": "with",
        "name": "Dune Sea Speedway",
        "location": "Merzouga, Morocco",
        "outline": "M 110 26 L 290 26 C 352 26 378 62 360 100 C 344 132 300 138 268 136 L 214 132 C 204 131 196 140 186 140 C 176 140 168 131 158 132 L 120 136 C 72 140 34 120 36 84 C 38 46 66 26 110 26 Z",
        "start": [200, 26],
        "temperature": (75, 105),
        "extremes": {"Sandstorm": 10, "Heatwave": 9, "Thunderstorm": 1},
    },
    {
        "id": "outback",
        "km": 1.931,
        "lap": 26.0,
        "coords": [-23.698, 133.881],
        "photo": "images/tracks/outback.jpg",
        "short": "Outback",
        "series": "Figure 8",
        "direction": "with",
        "name": "Outback Thunderdome",
        "location": "Alice Springs, Australia",
        "outline": "M 200 82 C 236 38 300 22 340 40 C 372 56 372 112 338 126 C 296 144 238 122 200 82 C 162 42 104 20 62 36 C 28 50 28 110 62 126 C 104 144 166 122 200 82 Z",
        "start": [200, 82],
        "temperature": (70, 102),
        "extremes": {"Heatwave": 9, "Sandstorm": 7, "Thunderstorm": 5},
    },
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

# Tracks that only race at night ("night": True) start once the sun is fully down
NIGHT_START_TIMES = [
    (21 * 60, 1),
    (22 * 60, 2),
    (23 * 60, 2),
]

# A small copy of each photo for the track picker's tiles
for _track in TRACKS:
    _track["thumb"] = _track["photo"].replace("images/tracks/", "images/tracks/thumbs/")

# Each track's time zone, so the feed can say what time it is anywhere else in the world
ZONES = {"daytona": "America/New_York", "indianapolis": "America/Indiana/Indianapolis", "bristol": "America/New_York",
         "martinsville": "America/New_York", "monaco": "Europe/Monaco", "silverstone": "Europe/London",
         "spa": "Europe/Brussels", "monza": "Europe/Rome", "suzuka": "Asia/Tokyo", "interlagos": "America/Sao_Paulo",
         "nurburgring": "Europe/Berlin", "cota": "America/Chicago", "singapore": "Asia/Singapore",
         "lasvegas": "America/Los_Angeles", "baku": "Asia/Baku", "zandvoort": "Europe/Amsterdam", "shuto": "Asia/Tokyo",
         "lofoten": "Europe/Oslo", "dunesea": "Africa/Casablanca", "outback": "Australia/Darwin"}
for _track in TRACKS:
    _track["zone"] = ZONES[_track["id"]]

# Who has won at the real tracks in real life (tools/build_track_history.py): by track id, a
# block for each series that races there
HISTORY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "track_history.json")
REAL_HISTORY = json.load(open(HISTORY_PATH, encoding="utf-8")) if os.path.exists(HISTORY_PATH) else {}

TRACK_IDS = {track["id"] for track in TRACKS}
TRACK_BY_ID = {track["id"]: track for track in TRACKS}


def pick_race_day(rng=random, track_id=None, lap_count=267):
    """
    Picks a track and the weather for a new race.

    Args:
        rng: Source of randomness (anything with choice, choices and randint), for tests.
        track_id (str, optional): The track the players chose. Any track at random if None.

    Returns:
        dict: The track's id, name, location, outline and start point, the local start
              time ("start_time", minutes after midnight; after dark at a night track),
              plus a "weather" dict with the condition, temperature, day's high and low
              (Fahrenheit), the track surface, and what the weather does to the racing (see
              backend.weather.describe), and the "forecast": how the weather will change
              during the race (backend.weather.forecast).
    """
    if track_id is None:
        track = rng.choice(TRACKS)
    else:
        track = next(t for t in TRACKS if t["id"] == track_id)
    choices = weather.odds(track)
    condition = rng.choices([name for name, _ in choices], weights=[weight for _, weight in choices])[0]
    temperature, high, low = weather.temperatures(condition, *track["temperature"], rng)
    start_times = NIGHT_START_TIMES if track.get("night") else START_TIMES

    return {
        "id": track["id"],
        "km": track["km"],
        "lap": track["lap"],
        "short": track["short"],
        "coords": track["coords"],
        "series": track["series"],
        "direction": track["direction"],
        "name": track["name"],
        "location": track["location"],
        "zone": track["zone"],
        "outline": track["outline"],
        "photo": track["photo"],
        "start": track["start"],
        "start_time": rng.choices([time for time, _ in start_times], weights=[weight for _, weight in start_times])[0],
        "weather": {
            "condition": condition,
            "temperature": temperature,
            "high": high,
            "low": low,
            **weather.air(condition, rng),
            **weather.describe(condition),
        },
        "forecast": weather.forecast(track, condition, lap_count, rng),
    }


# DarkScan – AI-Assisted Dark Pattern Recognition

## Overview

DarkScan is an AI-assisted full-stack web application designed to identify potential deceptive interface patterns in websites and applications.

The system combines rule-based detection, contextual AI classification, browser automation and optical character recognition to identify potential dark patterns and generate graded risk assessments.

## Features

- Website URL analysis
- Web application URL analysis
- Screenshot analysis using OCR
- HTML file analysis
- Contextual AI-based detection
- Rule-based pattern detection
- Graded risk scores
- Evidence-based analysis reports
- Risk visualization dashboard
- CSV report downloads
- Scan history using SQLite
- Dark pattern educational guide
- Responsive multi-page interface

## Dark Pattern Categories

1. Nagging
2. Obstruction
3. Sneaking
4. Interface Interference
5. Forced Action

## Technologies Used

### Frontend
- HTML5
- CSS3
- JavaScript

### Backend
- Python
- Flask

### Artificial Intelligence
- Hugging Face Transformers
- DeBERTa zero-shot classification model
- PyTorch

### Content Extraction
- Playwright
- BeautifulSoup
- Tesseract OCR
- Pillow

### Database
- SQLite

## AI Model

MoritzLaurer/deberta-v3-base-zeroshot-v1.1-all-33

The pretrained model performs contextual classification of selected text segments without requiring a custom-trained model.

The application combines AI findings with rule-based detection and uses heuristic risk scoring.

## Installation Guide

### Step 1: Download the Project

Download the repository using Code > Download ZIP.

Extract the ZIP file and open the extracted folder in VS Code.

### Step 2: Create a Virtual Environment

Open the Command Prompt terminal in VS Code.

Run:

    python -m venv venv

### Step 3: Activate the Virtual Environment

For Windows:

    venv\Scripts\activate.bat

For macOS or Linux:

    source venv/bin/activate

### Step 4: Install Dependencies

    python -m pip install -r requirements.txt

### Step 5: Install Playwright Browsers

    python -m playwright install

### Step 6: Install Tesseract OCR

Tesseract is required for screenshot analysis.

Windows users can install it using:

    winget install --id UB-Mannheim.TesseractOCR --exact

Ensure Tesseract is available in PATH or installed in its default Windows location.

### Step 7: Run the Application

    python app.py

Open the following address in your browser:

    http://127.0.0.1:5000

## How It Works

1. The user submits a URL, screenshot or HTML file.
2. The system extracts available content.
3. Rule-based detection identifies potential indicators.
4. The AI model analyzes selected text segments.
5. Findings are combined and evaluated.
6. Risk scores and supporting evidence are displayed.
7. Users can download reports or optionally save their scans.

## Limitations

- URL analysis covers a single rendered webpage.
- Restricted websites may prevent automated extraction.
- Native mobile applications require screenshots or accessible web versions.
- Screenshot analysis currently focuses on extracted text.
- The AI model analyzes selected text segments.
- Risk scores are heuristic estimates.
- Detection accuracy has not been formally validated.
- Zero findings do not guarantee the absence of dark patterns.
- The first AI scan may take longer due to model downloading and initialization.
- The application is intended for local use and requires additional security hardening before public deployment.

## Future Enhancements

- Multi-page website analysis
- Advanced visual interface detection
- Custom-trained dark pattern classification model
- Dataset-based accuracy evaluation
- Browser extension integration
- Secure cloud deployment

## Project Purpose

DarkScan is an academic research prototype developed to promote digital transparency, consumer awareness and responsible interface design.

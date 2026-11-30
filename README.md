
# FixFlow

Voice-first property maintenance and smart repair batching.

Built for Scaler × Wispr Flow — Build for Bharat.

## Problem

Tenants often have to repeatedly call or message landlords
to report maintenance issues. Landlords struggle to track
complaints and coordinate repairs efficiently.

## Solution

FixFlow allows tenants to report maintenance problems
using natural voice commands through Wispr Flow.

Landlords can manage complaints, group similar repairs,
schedule maintenance and resolve complaints using voice.

## Features

- Voice-first tenant and landlord portals
- Automatic tenant and complaint information extraction
- Multiple complaints from a single voice command
- Voice confirmation and cancellation
- Automatic complaint categorization
- Urgent complaint detection
- Smart repair batching
- Estimated contractor visit-charge savings
- Repair scheduling and status tracking
- Spoken responses
- Persistent SQLite database

## Technology Stack

- Python
- Flask
- SQLite
- HTML, CSS and JavaScript
- Wispr Flow
- Browser Speech Synthesis
- Docker and Docker Compose

## Run the Application

Requirements: Docker and Docker Compose.

Run:

    docker compose up --build

Open http://localhost:3000

No API keys or .env file are required.

## How to Use

Install Wispr Flow and configure your preferred shortcut.

Open the tenant portal and say:

"I'm Priya from flat 101. My kitchen tap is leaking."

Say "Confirm" to submit the complaint.

Open the landlord portal to manage complaints.

Example landlord commands:

- Show pending complaints.
- Group similar repairs.
- Schedule plumbing repairs tomorrow.
- Resolve complaint number 1.

Text input is available if Wispr Flow is not installed.

## Limitations

- This is a working prototype, not a production application.
- Complaint extraction uses rule-based processing.
- Repair savings use sample contractor visit charges.
- Authentication and real contractor booking are not implemented.
- Wispr Flow must be installed separately for voice input.
- Use fictional tenant information for demonstrations.

## Future Scope

- Tenant and landlord authentication
- Maintenance worker portal
- Property inspection mode
- Automated repair notifications
- Contractor integration
- Multilingual complaint processing

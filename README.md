# attendance-system.py
Anti-Proxy Smart College Attendance System Using Wi-Fi IP Subnet Verification &amp; Browser Device Fingerprinting
1. Abstract / Overview
Traditional college attendance methods—such as manual roll calls, paper sign-in sheets, and static QR code scans—are time-consuming and easily bypassed through proxy attendance. This project automates student attendance tracking using local network IP subnet verification and hardware-level browser device fingerprinting.

A student can mark Get-In (Present) and Get-Out only when their smartphone is physically connected to the official College Wi-Fi network (verified via IPv4 subnet matching). To prevent one student from marking attendance for friends connected to the same Wi-Fi, the system generates a persistent Device ID and enforces a strict 1-Device-to-1-Student lock, while automatically computing total campus duration between Get-In and Get-Out timestamps.

2. Problem Statement
Manual Overhead: Calling out 60+ roll numbers per lecture wastes valuable instructional time.

Location Spoofing & Proxy Attendance: Online forms and shared QR links allow absent students to mark attendance from hostels or outside campus.

Multi-Account Abuse on Shared Wi-Fi: Basic Wi-Fi-only systems still allow one student on campus to submit attendance for multiple friends using the same phone.

No Duration Tracking: Standard attendance systems record presence at a single moment rather than verifying how long a student stayed on campus.

3. Proposed Solution & Key Features
Automated College Wi-Fi Subnet Validation: Uses Python's ipaddress and socket modules to detect the host network's CIDR subnet (e.g., 10.230.117.0/24) and verify that every incoming student mobile IP belongs to the same local network.

Two-Way Anti-Proxy Device Binding: Combines browser persistence (localStorage) with device attributes (user agent, screen resolution, timezone, and CPU concurrency) to bind one unique DEV-XXXX ID per student per day—blocking both multi-student check-ins from one phone and cross-device Get-Outs.

Automated Get-In & Get-Out Duration Calculator: Logs exact entry and exit timestamps in SQLite, calculates total minutes spent on campus, and classifies attendance status (PRESENT (IN), PRESENT (COMPLETED), or SHORT ATTENDANCE).

Real-Time Live Dashboard: Provides an instant web interface accessible from any student smartphone browser without requiring a separate mobile app installation.

4. System Architecture & Workflow
Network Initialization: The Python Flask backend detects the college server's local IPv4 address and establishes the authorized /24 Wi-Fi subnet.

Student Connection & Fingerprinting: The student connects to College Wi-Fi, opens the portal URL on their mobile browser, and receives a unique client-side Device ID.

Get-In Verification:

Checks if Student Mobile IP ∈ College Wi-Fi Subnet.

Verifies that the Device ID is not already bound to another roll number today.

Stores the Get-In timestamp and binds the Device ID in SQLite.

Get-Out & Duration Calculation:

Re-verifies College Wi-Fi connectivity and matches the exact Get-In Device ID.

Computes Duration = Get-Out Time − Get-In Time and updates final attendance status.

5. Technology Stack
Backend: Python 3, Flask (http.server fallback supported)

Networking & Security: Python ipaddress, socket, Browser Device Fingerprinting (localStorage + hardware hash)

Database: SQLite3 (college_attendance.db)

Frontend: HTML5, CSS3, Vanilla JavaScript (Fetch API)

6. Resume Bullet Points (Ready to Copy)
Anti-Proxy Smart College Attendance System | Python, Flask, SQLite, JavaScript, Computer Networks

Built a full-stack attendance automation system that validates student mobile IPv4 addresses against the college Wi-Fi CIDR subnet to enforce physical campus presence.

Engineered a two-way browser device fingerprinting lock (1 Phone = 1 Roll No) to eliminate proxy check-ins and cross-device check-outs on shared Wi-Fi networks.

Automated Get-In/Get-Out timestamp logging and campus duration calculation with real-time SQLite persistence and a responsive mobile web dashboard.

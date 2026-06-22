import asyncio
import sys
import os
import random
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

# Add current directory to path so we can import app
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import engine, AsyncSessionLocal, Base
from app.models.models import Service, ServiceOffering, AssignmentGroup, Category, Subcategory, OfferingAssignmentMap, Incident, offering_category_map
from app.services.embedding import embedding_service
from app.core.logging import setup_logging, logger

setup_logging()

async def seed_data():
    async with AsyncSessionLocal() as db:
        logger.info("Starting comprehensive seed process for 15 specific issues...")
        
        # 1. Reset Database
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
        
        # 2. Seed Services
        services = {
            "IT Operations": Service(service_name="IT Operations"),
            "Network Services": Service(service_name="Network Services"),
            "Workplace Services": Service(service_name="Workplace Services"),
            "Security Services": Service(service_name="Security Services"),
            "Application & Cloud Services": Service(service_name="Application & Cloud Services")
        }
        db.add_all(services.values())
        await db.flush()

        # 3. Seed Offerings
        offerings = {
            "Laptops": ServiceOffering(service_id=services["IT Operations"].service_id, offering_name="Laptops"),
            "Email": ServiceOffering(service_id=services["IT Operations"].service_id, offering_name="Email"),
            "General IT Support": ServiceOffering(service_id=services["IT Operations"].service_id, offering_name="General IT Support"),
            "VPN": ServiceOffering(service_id=services["Network Services"].service_id, offering_name="VPN"),
            "Network Access": ServiceOffering(service_id=services["Network Services"].service_id, offering_name="Network Access"),
            "Printers": ServiceOffering(service_id=services["Workplace Services"].service_id, offering_name="Printers"),
            "Identity & Access": ServiceOffering(service_id=services["Security Services"].service_id, offering_name="Identity & Access"),
            "Security Operations": ServiceOffering(service_id=services["Security Services"].service_id, offering_name="Security Operations"),
            "SaaS & Apps": ServiceOffering(service_id=services["Application & Cloud Services"].service_id, offering_name="SaaS & Apps"),
            "Cloud & Databases": ServiceOffering(service_id=services["Application & Cloud Services"].service_id, offering_name="Cloud & Databases")
        }
        db.add_all(offerings.values())
        await db.flush()

        # 4. Seed Assignment Groups
        groups = {
            "Hardware Engineering": AssignmentGroup(assignment_group_name="Hardware Engineering"),
            "Service Desk": AssignmentGroup(assignment_group_name="L1 Service Desk"),
            "Network Engineering": AssignmentGroup(assignment_group_name="Network Engineering"),
            "Workplace Tech Support": AssignmentGroup(assignment_group_name="Workplace Tech Support"),
            "Identity & Access Management": AssignmentGroup(assignment_group_name="Identity & Access Management"),
            "Security L2": AssignmentGroup(assignment_group_name="Security L2"),
            "App Support L2": AssignmentGroup(assignment_group_name="App Support L2")
        }
        db.add_all(groups.values())
        await db.flush()

        # 5. Map Offerings to Groups
        mapping_data = [
            (offerings["Laptops"], groups["Hardware Engineering"]),
            (offerings["Email"], groups["Service Desk"]),
            (offerings["General IT Support"], groups["Service Desk"]),
            (offerings["VPN"], groups["Network Engineering"]),
            (offerings["Network Access"], groups["Network Engineering"]),
            (offerings["Printers"], groups["Workplace Tech Support"]),
            (offerings["Identity & Access"], groups["Identity & Access Management"]),
            (offerings["Security Operations"], groups["Security L2"]),
            (offerings["SaaS & Apps"], groups["App Support L2"]),
            (offerings["Cloud & Databases"], groups["App Support L2"])
        ]
        for off, grp in mapping_data:
            db.add(OfferingAssignmentMap(offering_id=off.offering_id, assignment_group_id=grp.assignment_group_id))
        await db.flush()

        # 6. Seed Categories
        categories = {
            "Hardware": Category(category_name="Hardware", description="Physical devices and hardware systems"),
            "Network": Category(category_name="Network", description="Network and connectivity systems"),
            "Access": Category(category_name="Access", description="Identity, credentials, and access systems"),
            "Software": Category(category_name="Software", description="Software applications and services"),
            "Service Request": Category(category_name="Service Request", description="General user requests"),
            "Security": Category(category_name="Security", description="Security alerts and policies")
        }
        db.add_all(categories.values())
        await db.flush()

        # 7. Map Offerings to Categories (Many-to-Many)
        off_cat_maps = [
            (offerings["Laptops"], categories["Hardware"]),
            (offerings["Email"], categories["Software"]),
            (offerings["General IT Support"], categories["Service Request"]),
            (offerings["VPN"], categories["Network"]),
            (offerings["Network Access"], categories["Network"]),
            (offerings["Printers"], categories["Hardware"]),
            (offerings["Identity & Access"], categories["Access"]),
            (offerings["Security Operations"], categories["Security"]),
            (offerings["SaaS & Apps"], categories["Software"]),
            (offerings["Cloud & Databases"], categories["Access"]),
            (offerings["Cloud & Databases"], categories["Network"])
        ]
        for off, cat in off_cat_maps:
            await db.execute(offering_category_map.insert().values(offering_id=off.offering_id, category_id=cat.category_id))
        await db.flush()

        # 8. Seed Subcategories (The 15 requested issues)
        subcats = {
            "Hardware Issues": Subcategory(category_id=categories["Hardware"].category_id, subcategory_name="Hardware Issues"),
            "Laptop Problems": Subcategory(category_id=categories["Hardware"].category_id, subcategory_name="Laptop Problems"),
            "Printer Issues": Subcategory(category_id=categories["Hardware"].category_id, subcategory_name="Printer Issues"),
            "VPN Issues": Subcategory(category_id=categories["Network"].category_id, subcategory_name="VPN Issues"),
            "Network Connectivity": Subcategory(category_id=categories["Network"].category_id, subcategory_name="Network Connectivity"),
            "Database Connectivity": Subcategory(category_id=categories["Network"].category_id, subcategory_name="Database Connectivity"),
            "Active Directory / AVD": Subcategory(category_id=categories["Access"].category_id, subcategory_name="Active Directory / AVD"),
            "Authentication Problems": Subcategory(category_id=categories["Access"].category_id, subcategory_name="Authentication Problems"),
            "Password Reset": Subcategory(category_id=categories["Access"].category_id, subcategory_name="Password Reset"),
            "Cloud Access": Subcategory(category_id=categories["Access"].category_id, subcategory_name="Cloud Access"),
            "Email Access Issues": Subcategory(category_id=categories["Software"].category_id, subcategory_name="Email Access Issues"),
            "Software Installation": Subcategory(category_id=categories["Software"].category_id, subcategory_name="Software Installation"),
            "Teams / Outlook Problems": Subcategory(category_id=categories["Software"].category_id, subcategory_name="Teams / Outlook Problems"),
            "Service Request": Subcategory(category_id=categories["Service Request"].category_id, subcategory_name="Service Request"),
            "Security Issues": Subcategory(category_id=categories["Security"].category_id, subcategory_name="Security Issues")
        }
        db.add_all(subcats.values())
        await db.flush()

        # 9. Detailed Incident Templates (10 unique entries per subcategory, total 150)
        incidents_data = [
            # 1. Hardware Issues
            {
                "short": "Faulty USB ports on dock",
                "desc": "My external keyboard and mouse keep disconnecting. I suspect the docking station USB ports are failing.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Hardware Issues"
            },
            {
                "short": "Monitor screen has black lines",
                "desc": "There are persistent vertical black lines running down the middle of my external monitor screen.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Hardware Issues"
            },
            {
                "short": "External hard drive not recognized",
                "desc": "I plugged in my company-issued backup drive, but it is not showing up in File Explorer. Tried different USB ports.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Hardware Issues"
            },
            {
                "short": "Laptop overheating and shutting down",
                "desc": "The fan makes a loud grinding noise and the laptop gets extremely hot, then abruptly shuts off after 20 minutes.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Hardware Issues"
            },
            {
                "short": "Docking station not powering on",
                "desc": "The power LED on my Dell docking station is completely dark, and it is not charging my laptop.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Hardware Issues"
            },
            {
                "short": "Headset microphone not working",
                "desc": "During calls, colleagues cannot hear me through my Jabra USB headset. Audio output works fine.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Hardware Issues"
            },
            {
                "short": "Webcam showing black screen",
                "desc": "The integrated webcam on my laptop display remains completely black when I try to turn it on in any app.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Hardware Issues"
            },
            {
                "short": "Wireless mouse sensor not responding",
                "desc": "The mouse cursor is frozen. I replaced the batteries and turned it off and on, but it still won't move.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Hardware Issues"
            },
            {
                "short": "Laptop keyboard missing keystrokes",
                "desc": "Several keys on the physical laptop keyboard, especially 'E' and 'T', do not register unless pressed very hard.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Hardware Issues"
            },
            {
                "short": "No sound from external speakers",
                "desc": "Audio works through my headphones, but when I disconnect them, no sound comes out of the desktop speakers.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Hardware Issues"
            },

            # 2. Laptop Problems
            {
                "short": "Laptop won't boot past logo screen",
                "desc": "When I turn on my laptop, it gets stuck on the Windows/Lenovo logo and doesn't load the login screen.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Laptop Problems"
            },
            {
                "short": "Laptop battery draining in 30 minutes",
                "desc": "My laptop only lasts about half an hour off the charger before turning off. The battery health report shows low capacity.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Laptop Problems"
            },
            {
                "short": "Blue screen of death on startup",
                "desc": "I am getting a blue screen error (BSOD) with code INACCESSIBLE_BOOT_DEVICE every time I start the laptop.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Laptop Problems"
            },
            {
                "short": "Laptop touchpad unresponsive",
                "desc": "The trackpad on my laptop has completely stopped responding to touch or clicks. I am currently using an external USB mouse.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Laptop Problems"
            },
            {
                "short": "Laptop chassis swollen near battery",
                "desc": "The bottom cover of my laptop is bulging and the trackpad is lifting up. I suspect a swollen lithium battery.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Laptop Problems"
            },
            {
                "short": "Laptop screen keeps flickering",
                "desc": "The display screen is constantly flickering and flashing black lines, making it impossible to read anything.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Laptop Problems"
            },
            {
                "short": "Laptop fan constantly running at high speed",
                "desc": "The internal fan is making a very loud whirring sound and running at full speed constantly, even when the laptop is idle.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Laptop Problems"
            },
            {
                "short": "Laptop not charging when plugged in",
                "desc": "The charging indicator light doesn't turn on and Windows says 'Plugged in, not charging'. Tried a different outlet.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Laptop Problems"
            },
            {
                "short": "Physical damage to laptop hinge",
                "desc": "The left hinge of my laptop screen is cracked and loose. The screen doesn't stay upright anymore.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Laptop Problems"
            },
            {
                "short": "Laptop frozen on black screen",
                "desc": "My laptop is turned on (power light is on and fan is spinning) but the display remains completely black and unresponsive.",
                "offering": "Laptops", "cat": "Hardware", "sub": "Laptop Problems"
            },

            # 3. VPN Issues
            {
                "short": "VPN connection drops every few minutes",
                "desc": "I get connected to the corporate VPN, but it randomly disconnects every 5 to 10 minutes while I am working.",
                "offering": "VPN", "cat": "Network", "sub": "VPN Issues"
            },
            {
                "short": "VPN error: Authentication failed",
                "desc": "I am trying to connect to the VPN but it keeps returning an authentication error, even though my password is correct.",
                "offering": "VPN", "cat": "Network", "sub": "VPN Issues"
            },
            {
                "short": "Unable to access internal sites over VPN",
                "desc": "I am connected to the Cisco AnyConnect VPN, but I cannot access internal intranet sites or databases.",
                "offering": "VPN", "cat": "Network", "sub": "VPN Issues"
            },
            {
                "short": "VPN client stuck on connecting status",
                "desc": "The GlobalProtect VPN client is stuck in the 'Connecting' phase indefinitely and never establishes a connection.",
                "offering": "VPN", "cat": "Network", "sub": "VPN Issues"
            },
            {
                "short": "No internet access when VPN is enabled",
                "desc": "As soon as I connect to the VPN, my internet browsing stops working entirely. Disconnecting restores my internet.",
                "offering": "VPN", "cat": "Network", "sub": "VPN Issues"
            },
            {
                "short": "VPN error: Gateway not reachable",
                "desc": "The VPN client displays an error saying 'The security gateway is not responding'. Working from home today.",
                "offering": "VPN", "cat": "Network", "sub": "VPN Issues"
            },
            {
                "short": "Slow network speeds while on VPN",
                "desc": "My download and upload speeds drop to less than 1 Mbps whenever the corporate VPN is connected.",
                "offering": "VPN", "cat": "Network", "sub": "VPN Issues"
            },
            {
                "short": "VPN connection failed - license limit reached",
                "desc": "Getting an error message saying 'VPN connection limit exceeded on server'. Please check server capacity.",
                "offering": "VPN", "cat": "Network", "sub": "VPN Issues"
            },
            {
                "short": "FortiClient VPN crashing on launch",
                "desc": "Every time I click the FortiClient VPN icon, it crashes immediately with a Windows application error.",
                "offering": "VPN", "cat": "Network", "sub": "VPN Issues"
            },
            {
                "short": "MFA prompt not appearing for VPN",
                "desc": "I enter my credentials in the VPN client, but it never triggers the Duo/Okta push notification on my mobile phone.",
                "offering": "VPN", "cat": "Network", "sub": "VPN Issues"
            },

            # 4. Network Connectivity
            {
                "short": "WiFi signal constantly dropping at desk",
                "desc": "The office wireless network connection drops every few minutes and then reconnects. Desk number 14.",
                "offering": "Network Access", "cat": "Network", "sub": "Network Connectivity"
            },
            {
                "short": "Ethernet port at desk not working",
                "desc": "I plugged my network cable into the wall port labeled LAN-42, but there is no link light and no internet connection.",
                "offering": "Network Access", "cat": "Network", "sub": "Network Connectivity"
            },
            {
                "short": "DNS resolution failing on workstation",
                "desc": "I cannot open any websites. Running network diagnostics shows 'DNS server not responding'.",
                "offering": "Network Access", "cat": "Network", "sub": "Network Connectivity"
            },
            {
                "short": "Extremely slow internet speeds in office",
                "desc": "Performing speed tests shows less than 5 Mbps download speed. Pages are loading extremely slowly.",
                "offering": "Network Access", "cat": "Network", "sub": "Network Connectivity"
            },
            {
                "short": "WiFi connected but no internet access",
                "desc": "My laptop connects to the corporate WiFi network, but displays 'Connected, no internet' with a yellow exclamation mark.",
                "offering": "Network Access", "cat": "Network", "sub": "Network Connectivity"
            },
            {
                "short": "IP address conflict warning",
                "desc": "A Windows popup says 'Another computer on this network has the same IP address'. I lost network access.",
                "offering": "Network Access", "cat": "Network", "sub": "Network Connectivity"
            },
            {
                "short": "Unable to connect to 'Guest-WiFi'",
                "desc": "The guest wireless network is prompting for credentials, but the standard guest password is not being accepted.",
                "offering": "Network Access", "cat": "Network", "sub": "Network Connectivity"
            },
            {
                "short": "Network latency and high packet loss",
                "desc": "I am experiencing severe lag in Teams calls. Ping tests to the gateway show 30% packet loss and high latency.",
                "offering": "Network Access", "cat": "Network", "sub": "Network Connectivity"
            },
            {
                "short": "Network cable damaged at workstation",
                "desc": "The RJ45 clip on my ethernet cable has broken off, and the cable keeps sliding out of my laptop's port.",
                "offering": "Network Access", "cat": "Network", "sub": "Network Connectivity"
            },
            {
                "short": "Entire floor network outage",
                "desc": "Everyone on the 4th floor has lost network connectivity at the same time. Both wired and wireless are offline.",
                "offering": "Network Access", "cat": "Network", "sub": "Network Connectivity"
            },

            # 5. Active Directory / AVD
            {
                "short": "AVD session frozen and unresponsive",
                "desc": "My Azure Virtual Desktop (AVD) session has completely frozen. I cannot click anything or close the window.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Active Directory / AVD"
            },
            {
                "short": "AVD login error: User profile failed",
                "desc": "Trying to log into Azure Virtual Desktop returns 'The User Profile Service failed the sign-in. User profile cannot be loaded.'",
                "offering": "Identity & Access", "cat": "Access", "sub": "Active Directory / AVD"
            },
            {
                "short": "Active Directory account locked out",
                "desc": "I received a notification that my domain account is locked. I need my Active Directory account unlocked.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Active Directory / AVD"
            },
            {
                "short": "AVD client showing black screen",
                "desc": "After entering my credentials, the AVD Remote Desktop client just displays a blank black screen and never loads.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Active Directory / AVD"
            },
            {
                "short": "AVD error: No resources available",
                "desc": "When launching my virtual workspace, it says 'No available resources. Please contact your system administrator.'",
                "offering": "Identity & Access", "cat": "Access", "sub": "Active Directory / AVD"
            },
            {
                "short": "Active Directory security groups missing",
                "desc": "I was recently added to a new team, but my Active Directory user account doesn't show membership in the required security groups.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Active Directory / AVD"
            },
            {
                "short": "Slow performance in Azure Virtual Desktop",
                "desc": "Typing lag and mouse movement delay inside my AVD session is making it very difficult to work today.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Active Directory / AVD"
            },
            {
                "short": "AVD printer redirection not working",
                "desc": "My local home printer is not showing up as an option inside my virtual desktop session.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Active Directory / AVD"
            },
            {
                "short": "Active Directory password out of sync",
                "desc": "I updated my password on the portal, but my laptop is still requiring the old password to log in locally.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Active Directory / AVD"
            },
            {
                "short": "AVD session disconnected unexpectedly",
                "desc": "My virtual desktop session randomly closed with an error saying 'The connection to the remote PC was lost.'",
                "offering": "Identity & Access", "cat": "Access", "sub": "Active Directory / AVD"
            },

            # 6. Email Access Issues
            {
                "short": "Outlook not syncing with Exchange server",
                "desc": "My Outlook inbox is not updating. The status bar at the bottom says 'Disconnected' or 'Trying to connect'.",
                "offering": "Email", "cat": "Software", "sub": "Email Access Issues"
            },
            {
                "short": "Cannot access work email via web browser",
                "desc": "I am trying to log into Outlook Web App (OWA) but get an HTTP 500 error after entering my credentials.",
                "offering": "Email", "cat": "Software", "sub": "Email Access Issues"
            },
            {
                "short": "Email inbox full quota warning",
                "desc": "I received a system email saying my mailbox is full, and now I cannot send or receive any new messages.",
                "offering": "Email", "cat": "Software", "sub": "Email Access Issues"
            },
            {
                "short": "Outlook mobile app won't open on iPhone",
                "desc": "When I tap the Outlook icon on my corporate phone, it flashes briefly and immediately closes.",
                "offering": "Email", "cat": "Software", "sub": "Email Access Issues"
            },
            {
                "short": "Emails stuck in Outlook Outbox",
                "desc": "I have three important emails stuck in my Outbox folder and they are not sending, even though my internet is active.",
                "offering": "Email", "cat": "Software", "sub": "Email Access Issues"
            },
            {
                "short": "Shared mailbox not appearing in Outlook",
                "desc": "I was granted access to info@company.com, but the shared mailbox is not showing up in my Outlook folder list.",
                "offering": "Email", "cat": "Software", "sub": "Email Access Issues"
            },
            {
                "short": "Outlook prompt for credentials repeating",
                "desc": "Outlook keeps populating a credential prompt window every few minutes. Re-entering my password does not stop it.",
                "offering": "Email", "cat": "Software", "sub": "Email Access Issues"
            },
            {
                "short": "Cannot send emails to external domains",
                "desc": "All my outgoing emails to external addresses are bouncing back with a 'Delivery Status Notification (Failure)' error.",
                "offering": "Email", "cat": "Software", "sub": "Email Access Issues"
            },
            {
                "short": "Search function in Outlook not working",
                "desc": "When I search for past emails in Outlook, it returns 'No results found' or displays incomplete results.",
                "offering": "Email", "cat": "Software", "sub": "Email Access Issues"
            },
            {
                "short": "Accidentally deleted emails recovery request",
                "desc": "I permanently deleted an entire folder of emails from my trash bin and need them restored from backup.",
                "offering": "Email", "cat": "Software", "sub": "Email Access Issues"
            },

            # 7. Authentication Problems
            {
                "short": "Okta MFA push notification not received",
                "desc": "I enter my username and password, but the Okta Verify push notification never arrives on my smartphone.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Authentication Problems"
            },
            {
                "short": "Account locked after password attempts",
                "desc": "My account has been locked out due to too many failed password attempts. Please unlock it.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Authentication Problems"
            },
            {
                "short": "MFA code from hardware token invalid",
                "desc": "The six-digit passcode from my physical RSA token is being rejected as invalid by the login page.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Authentication Problems"
            },
            {
                "short": "SSO login loop on corporate portal",
                "desc": "When I try to sign into the intranet, the browser loops between the SSO login page and the portal endlessly.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Authentication Problems"
            },
            {
                "short": "Duo mobile activation link expired",
                "desc": "I got a new phone and need a new Duo Mobile activation link to set up multi-factor authentication.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Authentication Problems"
            },
            {
                "short": "Smartcard reader not authenticating",
                "desc": "My corporate ID smartcard is inserted, but the system displays 'No smartcard found' or 'Authentication failed'.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Authentication Problems"
            },
            {
                "short": "Kerberos ticket authentication error",
                "desc": "Getting a 'Security database on the server does not have a computer account' error when signing into an internal site.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Authentication Problems"
            },
            {
                "short": "Biometric login failed on laptop",
                "desc": "Windows Hello fingerprint scanner is not recognizing my print. It keeps telling me to enter my PIN instead.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Authentication Problems"
            },
            {
                "short": "Yubikey security key not recognized",
                "desc": "When prompting for MFA, I insert my Yubikey and touch it, but the browser does not register the security key.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Authentication Problems"
            },
            {
                "short": "MFA registration failed for new hire",
                "desc": "I am setting up my security methods for the first time, but it keeps returning an error during the phone setup step.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Authentication Problems"
            },

            # 8. Software Installation
            {
                "short": "Request to install Adobe Acrobat Pro",
                "desc": "I need Adobe Acrobat Pro installed on my laptop to edit PDF contracts. I have manager approval.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Software Installation"
            },
            {
                "short": "Software Center installation failed",
                "desc": "I tried to install VS Code from the Software Center, but it failed with error code 0x87D00324.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Software Installation"
            },
            {
                "short": "Microsoft Office installation corrupted",
                "desc": "Excel and Word are throwing errors about missing DLL files. I think the Office installation is corrupted and needs reinstalling.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Software Installation"
            },
            {
                "short": "Request for Python and Anaconda",
                "desc": "As a data analyst, I need Python and Anaconda installed on my machine. Please provide admin privileges or push the software.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Software Installation"
            },
            {
                "short": "Unable to update Google Chrome",
                "desc": "Chrome is showing an 'Update failed (error: 7)' message. I need the latest version to run web applications.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Software Installation"
            },
            {
                "short": "Docker Desktop installation error",
                "desc": "Installing Docker Desktop on my Windows laptop failed with a virtualization error. WSL2 is already enabled.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Software Installation"
            },
            {
                "short": "Request to install specialized CAD software",
                "desc": "Need AutoCAD installed for the upcoming engineering design project. Approval has been attached to the request.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Software Installation"
            },
            {
                "short": "Intune company portal app failed to install",
                "desc": "I am trying to install a required app from the Intune Company Portal, but it gets stuck on 'Pending' indefinitely.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Software Installation"
            },
            {
                "short": "Antivirus software won't update",
                "desc": "The SentinelOne agent is showing a warning that its threat definitions are out of date and won't update automatically.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Software Installation"
            },
            {
                "short": "Unapproved software removal alert",
                "desc": "I received a security alert saying I have unapproved software installed. I need help removing it cleanly from my system.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Software Installation"
            },

            # 9. Printer Issues
            {
                "short": "Paper jam in Tray 2 of office printer",
                "desc": "The main copier on the 2nd floor has a paper jam in Tray 2. The screen shows a diagram to clear it, but it remains jammed.",
                "offering": "Printers", "cat": "Hardware", "sub": "Printer Issues"
            },
            {
                "short": "Printer printing blank pages",
                "desc": "When I send print jobs to the department printer, it feeds the paper through but prints completely blank pages.",
                "offering": "Printers", "cat": "Hardware", "sub": "Printer Issues"
            },
            {
                "short": "Cannot connect to network printer",
                "desc": "I am trying to add the printer 'PRT-MKTG-01' to my laptop, but Windows says 'Printer not found on the network'.",
                "offering": "Printers", "cat": "Hardware", "sub": "Printer Issues"
            },
            {
                "short": "Printer showing offline status",
                "desc": "The main printer in the hallway is physically turned on, but on my computer, it shows as 'Offline' in the printer queue.",
                "offering": "Printers", "cat": "Hardware", "sub": "Printer Issues"
            },
            {
                "short": "Toner replacement needed for department printer",
                "desc": "The print quality is very faint and the printer screen says 'Replace black toner cartridge'. Desk 12 area.",
                "offering": "Printers", "cat": "Hardware", "sub": "Printer Issues"
            },
            {
                "short": "Print jobs stuck in queue",
                "desc": "I sent five documents to the printer, but they are stuck in the queue and won't print. Other people's jobs are also blocked.",
                "offering": "Printers", "cat": "Hardware", "sub": "Printer Issues"
            },
            {
                "short": "Printer printing garbled text",
                "desc": "Every document I print comes out as pages of weird symbols, random characters, and garbled text.",
                "offering": "Printers", "cat": "Hardware", "sub": "Printer Issues"
            },
            {
                "short": "Double-sided printing not working",
                "desc": "I selected two-sided printing in the settings, but the printer is still printing everything on separate single pages.",
                "offering": "Printers", "cat": "Hardware", "sub": "Printer Issues"
            },
            {
                "short": "Scanner function on printer failed",
                "desc": "I can print documents fine, but when I try to scan a document to email, it displays 'Scan to email failed'.",
                "offering": "Printers", "cat": "Hardware", "sub": "Printer Issues"
            },
            {
                "short": "Printer squeaking loudly while printing",
                "desc": "The printer is making a loud squeaking and grinding noise during print jobs. It seems like a roller issue.",
                "offering": "Printers", "cat": "Hardware", "sub": "Printer Issues"
            },

            # 10. Password Reset
            {
                "short": "Forgotten password for active directory account",
                "desc": "I forgot my network password over the weekend and cannot log into my computer. Need a password reset.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Password Reset"
            },
            {
                "short": "Password reset for HR Portal",
                "desc": "I need my password reset for the Workday HR portal. I am locked out after entering the wrong password.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Password Reset"
            },
            {
                "short": "Expired password renewal help",
                "desc": "My password expired today and I forgot to change it. Now I cannot access any company applications.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Password Reset"
            },
            {
                "short": "Password reset for legacy inventory database",
                "desc": "I need to reset my login password for the old inventory tracking database. It does not use my Windows credentials.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Password Reset"
            },
            {
                "short": "Temporary password not working",
                "desc": "The service desk gave me a temporary password, but when I enter it, the login page says it is incorrect or expired.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Password Reset"
            },
            {
                "short": "Password reset link not received",
                "desc": "I clicked 'Forgot Password' on the learning portal, but the password reset link email has not arrived in my inbox.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Password Reset"
            },
            {
                "short": "Reset password for shared department login",
                "desc": "The password for our shared training environment account needs to be reset so our team can access the test server.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Password Reset"
            },
            {
                "short": "Password reset for mobile email profile",
                "desc": "My phone is prompting me for a password update for the Exchange server profile, and my current AD password isn't working.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Password Reset"
            },
            {
                "short": "Admin password reset for local machine",
                "desc": "I need to perform a task that requires local admin privileges and need my local admin account password reset.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Password Reset"
            },
            {
                "short": "Self-service password reset tool error",
                "desc": "I tried to use the self-service portal to reset my password, but it failed with an error saying 'Verification failed'.",
                "offering": "Identity & Access", "cat": "Access", "sub": "Password Reset"
            },

            # 11. Teams / Outlook Problems
            {
                "short": "Teams microphone audio cutting out",
                "desc": "During Microsoft Teams meetings, others say my audio cuts out frequently, though my internet connection is stable.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Teams / Outlook Problems"
            },
            {
                "short": "Outlook crashing when opening calendar",
                "desc": "Outlook works fine until I click on the Calendar icon, at which point the entire application crashes and restarts.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Teams / Outlook Problems"
            },
            {
                "short": "Teams status stuck on 'Away'",
                "desc": "My Microsoft Teams status is stuck on 'Away' and won't change to 'Available' even when I am actively using the application.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Teams / Outlook Problems"
            },
            {
                "short": "Outlook search indexing broken",
                "desc": "Searching for emails in Outlook is extremely slow and results are incomplete. The status says indexing is in progress.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Teams / Outlook Problems"
            },
            {
                "short": "Cannot join Teams meeting link",
                "desc": "When I click a Teams meeting link, the web browser opens but the Teams desktop app fails to launch and join.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Teams / Outlook Problems"
            },
            {
                "short": "Outlook signature not updating",
                "desc": "I updated my email signature in Outlook settings, but it keeps reverting back to the old signature for new emails.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Teams / Outlook Problems"
            },
            {
                "short": "Teams camera not recognized in meetings",
                "desc": "In Teams device settings, it says 'No camera found', although my webcam works perfectly fine in Zoom.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Teams / Outlook Problems"
            },
            {
                "short": "Outlook add-in causing app to crash",
                "desc": "The Zoom Outlook add-in is causing Outlook to crash on startup. I need to disable or reinstall the add-in.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Teams / Outlook Problems"
            },
            {
                "short": "Teams messages not sending or receiving",
                "desc": "My Teams messages are showing a red exclamation mark and failing to send. I am also not receiving messages from others.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Teams / Outlook Problems"
            },
            {
                "short": "Outlook rules not running automatically",
                "desc": "The rules I created to sort emails into folders are not running automatically. I have to run them manually.",
                "offering": "SaaS & Apps", "cat": "Software", "sub": "Teams / Outlook Problems"
            },

            # 12. Database Connectivity
            {
                "short": "Cannot connect to SQL Server database",
                "desc": "Getting a 'Connection timed out' error when trying to connect to the SQL Server database via SSMS.",
                "offering": "Cloud & Databases", "cat": "Network", "sub": "Database Connectivity"
            },
            {
                "short": "PostgreSQL database connection refused",
                "desc": "The application backend is throwing an error: 'Connection refused. Is the database running on host 10.0.1.5?'",
                "offering": "Cloud & Databases", "cat": "Network", "sub": "Database Connectivity"
            },
            {
                "short": "Oracle DB client configuration error",
                "desc": "I am getting a 'TNS:could not resolve the connect identifier' error when trying to connect to the Oracle database.",
                "offering": "Cloud & Databases", "cat": "Network", "sub": "Database Connectivity"
            },
            {
                "short": "Database query timeout on reporting server",
                "desc": "Any query I run against the reporting database takes longer than 30 seconds and then terminates with a timeout error.",
                "offering": "Cloud & Databases", "cat": "Network", "sub": "Database Connectivity"
            },
            {
                "short": "Database login failed for user",
                "desc": "Getting a 'Login failed for user sa' error when launching our internal inventory app. Password might have changed.",
                "offering": "Cloud & Databases", "cat": "Network", "sub": "Database Connectivity"
            },
            {
                "short": "ODBC driver connection failed",
                "desc": "The Excel-to-SQL data import is failing with an ODBC connection error: 'Data source name not found'.",
                "offering": "Cloud & Databases", "cat": "Network", "sub": "Database Connectivity"
            },
            {
                "short": "MongoDB connection string invalid",
                "desc": "The Node.js backend app fails to start because of a connection error: 'Invalid connection string scheme'.",
                "offering": "Cloud & Databases", "cat": "Network", "sub": "Database Connectivity"
            },
            {
                "short": "Read-only database permission error",
                "desc": "I am connected to the production database but cannot execute insert queries. Getting an 'Access denied' error.",
                "offering": "Cloud & Databases", "cat": "Network", "sub": "Database Connectivity"
            },
            {
                "short": "Database connection pool exhausted",
                "desc": "The web server is throwing an HTTP 503 error. The logs show 'Connection pool exhausted. No free connections in pool.'",
                "offering": "Cloud & Databases", "cat": "Network", "sub": "Database Connectivity"
            },
            {
                "short": "VPN required for database connection",
                "desc": "I am trying to connect to the database from home but it keeps failing. I forgot if it requires a specific port open.",
                "offering": "Cloud & Databases", "cat": "Network", "sub": "Database Connectivity"
            },

            # 13. Cloud Access
            {
                "short": "AWS Console login MFA error",
                "desc": "I am entering the correct credentials and MFA token, but the AWS console says 'Authentication failed' and won't log me in.",
                "offering": "Cloud & Databases", "cat": "Access", "sub": "Cloud Access"
            },
            {
                "short": "Unable to access Azure Portal",
                "desc": "I get an access denied error when navigating to portal.azure.com. I need my cloud engineer permissions restored.",
                "offering": "Cloud & Databases", "cat": "Access", "sub": "Cloud Access"
            },
            {
                "short": "Google Cloud subscription inactive error",
                "desc": "Getting an error: 'This project is linked to an inactive billing account' when trying to launch a GCE virtual machine.",
                "offering": "Cloud & Databases", "cat": "Access", "sub": "Cloud Access"
            },
            {
                "short": "Cloud storage bucket access denied",
                "desc": "I am trying to upload files to our AWS S3 bucket but keep receiving an 'Access Denied' error message.",
                "offering": "Cloud & Databases", "cat": "Access", "sub": "Cloud Access"
            },
            {
                "short": "SharePoint site access request",
                "desc": "I need permissions to access the corporate SharePoint portal for the HR department's onboarding materials.",
                "offering": "Cloud & Databases", "cat": "Access", "sub": "Cloud Access"
            },
            {
                "short": "OneDrive sync error on desktop",
                "desc": "The OneDrive client on my taskbar has a red cross icon and says 'Sync paused. Click here to sign in', but signing in fails.",
                "offering": "Cloud & Databases", "cat": "Access", "sub": "Cloud Access"
            },
            {
                "short": "Cloud VM instance unresponsive",
                "desc": "I cannot SSH into our staging server on AWS EC2. The connection just times out. The console shows it is running.",
                "offering": "Cloud & Databases", "cat": "Access", "sub": "Cloud Access"
            },
            {
                "short": "SaaS application license expired",
                "desc": "When logging into Salesforce, it says 'Your user license has been deactivated'. Please reactivate my account.",
                "offering": "Cloud & Databases", "cat": "Access", "sub": "Cloud Access"
            },
            {
                "short": "Cloud database access restricted by IP",
                "desc": "I am working from a hotel and cannot connect to our RDS database. I suspect my temporary IP needs to be whitelisted.",
                "offering": "Cloud & Databases", "cat": "Access", "sub": "Cloud Access"
            },
            {
                "short": "GitHub organization invitation expired",
                "desc": "I received a GitHub invitation to join the corporate organization, but it has expired. Please send a new invitation.",
                "offering": "Cloud & Databases", "cat": "Access", "sub": "Cloud Access"
            },

            # 14. Service Request
            {
                "short": "Request for new computer monitor",
                "desc": "I would like to request an additional 24-inch monitor for my desk setup to improve productivity. Manager has approved.",
                "offering": "General IT Support", "cat": "Service Request", "sub": "Service Request"
            },
            {
                "short": "Request software license key for Snagit",
                "desc": "I need a license key for Snagit. Our department bought several licenses, and I need one assigned to me.",
                "offering": "General IT Support", "cat": "Service Request", "sub": "Service Request"
            },
            {
                "short": "Request temporary admin privileges",
                "desc": "I need to run a developer tool that requires local administrator rights for the next 24 hours. Approval attached.",
                "offering": "General IT Support", "cat": "Service Request", "sub": "Service Request"
            },
            {
                "short": "Request ergonomic keyboard and mouse",
                "desc": "I am requesting an ergonomic keyboard and mouse setup due to wrist strain. Doctor recommendation is available.",
                "offering": "General IT Support", "cat": "Service Request", "sub": "Service Request"
            },
            {
                "short": "Request hardware upgrade for laptop RAM",
                "desc": "My laptop has only 8GB of RAM and runs very slowly when developing. I would like to request an upgrade to 16GB.",
                "offering": "General IT Support", "cat": "Service Request", "sub": "Service Request"
            },
            {
                "short": "Request replacement laptop charger",
                "desc": "I left my laptop charger in a hotel room during a business trip. Need a replacement charger shipped to my home.",
                "offering": "General IT Support", "cat": "Service Request", "sub": "Service Request"
            },
            {
                "short": "Request access to team distribution list",
                "desc": "Please add my email address to the engineering-all@company.com email distribution list.",
                "offering": "General IT Support", "cat": "Service Request", "sub": "Service Request"
            },
            {
                "short": "Request new corporate mobile phone",
                "desc": "My current work phone is 4 years old and has a broken camera. Requesting a replacement mobile device.",
                "offering": "General IT Support", "cat": "Service Request", "sub": "Service Request"
            },
            {
                "short": "Request desk setup for new team member",
                "desc": "We have a new hire starting next Monday. Need to request a dock, monitors, keyboard, and mouse set up at desk 104.",
                "offering": "General IT Support", "cat": "Service Request", "sub": "Service Request"
            },
            {
                "short": "Request guest WiFi credentials for client",
                "desc": "We have external clients visiting our office tomorrow. Requesting temporary guest WiFi access credentials.",
                "offering": "General IT Support", "cat": "Service Request", "sub": "Service Request"
            },

            # 15. Security Issues
            {
                "short": "Phishing email reported by employee",
                "desc": "I received a suspicious email asking me to click a link to verify my bank details. I suspect it is a phishing attempt.",
                "offering": "Security Operations", "cat": "Security", "sub": "Security Issues"
            },
            {
                "short": "Antivirus alert: Malware detected",
                "desc": "My laptop's antivirus software (SentinelOne) popped up an alert saying a malicious file was detected and quarantined.",
                "offering": "Security Operations", "cat": "Security", "sub": "Security Issues"
            },
            {
                "short": "Lost laptop security report",
                "desc": "I accidentally left my company laptop on a train. I need to report this security incident so it can be remotely locked.",
                "offering": "Security Operations", "cat": "Security", "sub": "Security Issues"
            },
            {
                "short": "Suspicious login alert from AWS account",
                "desc": "I received an automated security notification about a login to my AWS account from an unrecognized IP address.",
                "offering": "Security Operations", "cat": "Security", "sub": "Security Issues"
            },
            {
                "short": "USB drive blocked by security policy",
                "desc": "I plugged in a personal USB drive to copy some photos, but a security alert says 'USB storage devices are blocked'.",
                "offering": "Security Operations", "cat": "Security", "sub": "Security Issues"
            },
            {
                "short": "Ransomware pop-up on web browser",
                "desc": "My browser redirected to a screen claiming my files are encrypted and demanding payment. I closed the window but am worried.",
                "offering": "Security Operations", "cat": "Security", "sub": "Security Issues"
            },
            {
                "short": "Unauthorized access to team folder",
                "desc": "I noticed an unknown user account has been added to our department's private Google Drive folder. Need an audit.",
                "offering": "Security Operations", "cat": "Security", "sub": "Security Issues"
            },
            {
                "short": "Stolen corporate access badge",
                "desc": "My physical office entry badge was stolen out of my bag last night. Please deactivate it immediately for security.",
                "offering": "Security Operations", "cat": "Security", "sub": "Security Issues"
            },
            {
                "short": "Data leak warning: Sensitive data in chat",
                "desc": "A security bot in Slack warned me that I posted a password in a public channel. I deleted the post but need advice.",
                "offering": "Security Operations", "cat": "Security", "sub": "Security Issues"
            },
            {
                "short": "Firewall blocking corporate application",
                "desc": "The local Windows Defender Firewall has blocked incoming connections for our developer IDE. Need it whitelisted.",
                "offering": "Security Operations", "cat": "Security", "sub": "Security Issues"
            }
        ]

        logger.info(f"Generating initial database records for {len(incidents_data)} templates...")
        
        # We will loop through each incident data item, get their exact foreign key IDs, 
        # and insert the incident.
        for i, item in enumerate(incidents_data):
            off_obj = offerings[item["offering"]]
            cat_obj = categories[item["cat"]]
            sub_obj = subcats[item["sub"]]
            
            # Find matching assignment group for this offering
            ag_id = None
            for off, grp in mapping_data:
                if off.offering_name == item["offering"]:
                    ag_id = grp.assignment_group_id
                    break

            short_title = f"{item['short']} (#{i + 1001})"
            desc_body = f"{item['desc']} (Reported via {random.choice(['Portal', 'Phone', 'Email', 'Chat'])})"

            incident = Incident(
                short_description=short_title,
                description=desc_body,
                service_id=off_obj.service_id,
                offering_id=off_obj.offering_id,
                assignment_group_id=ag_id,
                category_id=cat_obj.category_id,
                subcategory_id=sub_obj.subcategory_id,
                embedding=None # Will be computed during sync
            )
            db.add(incident)

        await db.commit()
        logger.info(f"Database seed records created in Postgres.")

        # 10. Feed Postgres seeded incidents to ServiceNow JSON database
        logger.info("Feeding seeded PostgreSQL incidents into ServiceNow simulated platform...")
        from app.services.servicenow import servicenow_service
        fed_count = await servicenow_service.feed_postgres_incidents(db)
        logger.info(f"Fed {fed_count} incidents into ServiceNow simulated JSON database.")

        # 11. Run Sync: fetch from ServiceNow, compute embeddings, index in ChromaDB & Postgres
        logger.info("Synchronizing ServiceNow incidents to ChromaDB and PostgreSQL relational cache...")
        from app.api.servicenow import sync_from_servicenow
        sync_res = await sync_from_servicenow(db)
        logger.info(f"ServiceNow sync completed successfully: {sync_res['message']}")

if __name__ == "__main__":
    asyncio.run(seed_data())

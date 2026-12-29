
import json
import re
from pathlib import Path
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_FOLDER = PROJECT_ROOT / "data" / "evaluation"
PROCESSED_FOLDER = PROJECT_ROOT / "data" / "processed"
KB_FOLDER = PROJECT_ROOT / "data" / "knowledge_base"
REPORT_FOLDER = PROJECT_ROOT / "reports"

DATASET_FOLDER.mkdir(
    parents=True,
    exist_ok=True
)


def normalize_for_overlap(text):
    if not isinstance(text, str):
        return ""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def load_reference_corpus():
    """Load training, raw-processed, and knowledge-base texts to prevent data leakage."""
    reference_texts = set()

    for csv_name in ("train.csv", "test.csv", "scam_dataset.csv"):
        csv_path = PROCESSED_FOLDER / csv_name
        if csv_path.exists():
            df = pd.read_csv(csv_path, keep_default_na=False)
            for col in ("message", "clean_message", "content"):
                if col in df.columns:
                    for val in df[col]:
                        norm = normalize_for_overlap(val)
                        if norm:
                            reference_texts.add(norm)

    if KB_FOLDER.exists():
        for txt_file in KB_FOLDER.glob("*.txt"):
            for line in txt_file.read_text(encoding="utf-8").splitlines():
                norm = normalize_for_overlap(line)
                if len(norm.split()) >= 4:
                    reference_texts.add(norm)

    return reference_texts


def create_dataset(input_type, samples, reference_corpus):

    records = []
    seen_eval = set()
    removed_overlap = 0

    for sample in samples:
        norm = normalize_for_overlap(sample["content"])
        if not norm or norm in reference_corpus or norm in seen_eval:
            removed_overlap += 1
            continue
        seen_eval.add(norm)

        records.append({
            "id": f"{input_type}_{len(records) + 1:03d}",
            "input_type": input_type,
            "content": sample["content"],
            "sender": sample.get("sender", ""),
            "subject": sample.get("subject", ""),
            "label": sample["label"],
            "category": sample["category"]
        })

    dataframe = pd.DataFrame(records)

    file_path = (
        DATASET_FOLDER /
        f"{input_type}_dataset.csv"
    )

    dataframe.to_csv(
        file_path,
        index=False,
        encoding="utf-8"
    )

    print(f"\nDataset: {input_type.upper()}")
    print("Total samples:", len(dataframe))
    print("Overlap/duplicates removed:", removed_overlap)
    print("Scam:", int((dataframe["label"] == 1).sum()))
    print("Legitimate:", int((dataframe["label"] == 0).sum()))
    print("Saved to:", file_path)

    return dataframe, removed_overlap


def prepare_url_dataset(reference_corpus):

    # Reserved .example domains and well-known public domains for independent evaluation.

    samples = [
        {"content": "http://sbi-kyc-verify-account.example/login", "label": 1, "category": "brand_impersonation_kyc"},
        {"content": "http://paypal-security-update-check.example/signin", "label": 1, "category": "brand_impersonation_paypal"},
        {"content": "http://hdfc-netbanking-password-reset.example/verify", "label": 1, "category": "brand_impersonation_hdfc"},
        {"content": "http://amazon-free-reward-claim.example/wallet", "label": 1, "category": "brand_impersonation_reward"},
        {"content": "http://icici-otp-account-verify.example/secure", "label": 1, "category": "brand_impersonation_icici"},
        {"content": "http://secure-bank-login-otp-update.example/account/verify", "label": 1, "category": "keyword_heavy_phishing"},
        {"content": "http://claim-free-lottery-wallet-payment.example/update", "label": 1, "category": "lottery_phishing"},
        {"content": "http://microsoft-account-password-verify.example/login", "label": 1, "category": "brand_impersonation_ms"},
        {"content": "http://google-reward-account-login.example/claim", "label": 1, "category": "brand_impersonation_google"},
        {"content": "http://courier-parcel-payment-verify.example/secure/login", "label": 1, "category": "courier_phishing"},
        {"content": "https://xn--pypal-verify-account.example/login", "label": 1, "category": "punycode_phishing"},
        {"content": "http://urgent-kyc-bank-wallet-password.example/login/verify/account", "label": 1, "category": "credential_harvesting"},
        {"content": "http://login.verify.secure.bank.update-portal.example/otp", "label": 1, "category": "subdomain_phishing"},
        {"content": "https://www.google.com", "label": 0, "category": "search_engine"},
        {"content": "https://www.wikipedia.org", "label": 0, "category": "education"},
        {"content": "https://github.com", "label": 0, "category": "technology"},
        {"content": "https://www.rbi.org.in", "label": 0, "category": "official_banking_regulator"},
        {"content": "https://www.india.gov.in", "label": 0, "category": "government"},
        {"content": "https://www.python.org", "label": 0, "category": "technology"},
        {"content": "https://developer.mozilla.org", "label": 0, "category": "documentation"},
        {"content": "https://www.who.int", "label": 0, "category": "health_organization"},
        {"content": "https://www.isro.gov.in", "label": 0, "category": "space_agency"},
        {"content": "https://docs.fastapi.tiangolo.com", "label": 0, "category": "documentation"},
        {"content": "https://www.unesco.org", "label": 0, "category": "international_org"},
        {"content": "https://www.nasa.gov", "label": 0, "category": "government_science"}
    ]

    return create_dataset("url", samples, reference_corpus)


def prepare_sms_dataset(reference_corpus):

    samples = [
        {"content": "URGENT: Your savings card is suspended today. Reply with your 6-digit OTP to reactivate.", "label": 1, "category": "otp_fraud"},
        {"content": "Congrats! You were selected in our festive lucky draw of Rs 2,50,000. Pay Rs 1,200 tax to claim.", "label": 1, "category": "lottery_fraud"},
        {"content": "Customs clearance pending for parcel #IND8821. Pay Rs 850 release fee immediately via link.", "label": 1, "category": "courier_fraud"},
        {"content": "Part-time online data entry opening: earn Rs 6,500 daily. Transfer Rs 999 registration deposit now.", "label": 1, "category": "job_fraud"},
        {"content": "To receive your Rs 4,500 electricity cashback, open your payment app and enter your UPI PIN.", "label": 1, "category": "upi_fraud"},
        {"content": "Final notice: Your PAN KYC has expired. Your netbanking will freeze in 2 hours unless verified.", "label": 1, "category": "kyc_fraud"},
        {"content": "Install AnyDesk on your phone and read the 9-digit session code to unlock your pending refund.", "label": 1, "category": "remote_access_fraud"},
        {"content": "You have an approved Rs 1,50,000 instant loan. Pay Rs 1,500 processing charge for disbursement.", "label": 1, "category": "loan_fee_fraud"},
        {"content": "Your SIM card will be deactivated tonight due to missing KYC. Call our agent and share CVV.", "label": 1, "category": "kyc_cvv_fraud"},
        {"content": "Approve the UPI collect request of Rs 3,000 on your phone to receive your merchant bonus.", "label": 1, "category": "upi_collect_fraud"},
        {"content": "Police cyber notice: A parcel with banned goods is under your Aadhaar. Transfer security amount now.", "label": 1, "category": "digital_arrest_fraud"},
        {"content": "Double your crypto deposit within 24 hours with guaranteed profits. Send Rs 5,000 to join.", "label": 1, "category": "investment_fraud"},
        {"content": "Reminder: Your dental checkup is scheduled for Thursday at 4:30 PM at City Clinic.", "label": 0, "category": "appointment"},
        {"content": "839204 is your one-time code for login. Never share this OTP with any caller or representative.", "label": 0, "category": "legitimate_otp"},
        {"content": "Your grocery order #49102 has been dropped at your doorstep by the delivery partner.", "label": 0, "category": "delivery_notification"},
        {"content": "Monthly e-statement for April is ready. View it inside the official mobile banking application.", "label": 0, "category": "bank_notification"},
        {"content": "Campus shuttle route 4 will depart from the main gate at 8:15 AM tomorrow morning.", "label": 0, "category": "college_notification"},
        {"content": "Your electricity bill of Rs 1,420 for meter #99214 has been paid successfully. Thank you.", "label": 0, "category": "utility_receipt"},
        {"content": "Security tip: Banks never call asking for your ATM PIN, CVV, or remote screen sharing access.", "label": 0, "category": "security_awareness"},
        {"content": "Hey, are we still meeting at the library after the afternoon lecture to review slides?", "label": 0, "category": "personal_chat"},
        {"content": "Your train ticket PNR 4829104412 is confirmed in coach B3, berth 24 for May 12.", "label": 0, "category": "travel_alert"},
        {"content": "Thank you for visiting Horizon Pharmacy. Your prescription receipt is attached at the counter.", "label": 0, "category": "retail_receipt"},
        {"content": "Class rescheduled: Software Engineering lab will meet in Room 302 instead of Lab B today.", "label": 0, "category": "academic_update"},
        {"content": "Your broadband plan of 100 Mbps was renewed automatically for the upcoming billing cycle.", "label": 0, "category": "subscription_notice"},
        {"content": "Do not share your verification code with anyone; our support team will never request it.", "label": 0, "category": "security_awareness"}
    ]

    return create_dataset("sms", samples, reference_corpus)


def prepare_email_dataset(reference_corpus):

    samples = [
        {"sender": "hr-onboarding@example.com", "subject": "Urgent Joining Fee Required", "content": "Congratulations on passing screening. Pay Rs 4,500 training deposit today to issue your offer letter.", "label": 1, "category": "job_fraud"},
        {"sender": "claims-desk@example.com", "subject": "Unclaimed Prize Notification", "content": "Your email won $75,000 in our annual raffle. Wire a Rs 2,500 clearance fee to unlock funds.", "label": 1, "category": "lottery_fraud"},
        {"sender": "security-alert@example.com", "subject": "Mailbox Suspension Notice", "content": "Your corporate inbox will be deleted in 3 hours. Reply immediately with your username and password.", "label": 1, "category": "credential_phishing"},
        {"sender": "customs-express@example.com", "subject": "Held Shipment Clearance", "content": "A courier package addressed to you is seized. Transfer Rs 3,200 customs charge immediately.", "label": 1, "category": "courier_fraud"},
        {"sender": "wealth-partners@example.com", "subject": "Guaranteed 300% Monthly Returns", "content": "Deposit Rs 25,000 into our trading pool today for guaranteed risk-free double returns next week.", "label": 1, "category": "investment_fraud"},
        {"sender": "kyc-desk@example.com", "subject": "Mandatory KYC Freeze Warning", "content": "Your savings account is restricted. Submit your debit card CVV and OTP immediately to unblock.", "label": 1, "category": "kyc_phishing"},
        {"sender": "tax-refund@example.com", "subject": "Pending Income Tax Refund", "content": "You are eligible for a Rs 18,400 refund. Pay a Rs 499 verification fee and share your bank PIN.", "label": 1, "category": "refund_scam"},
        {"sender": "remote-help@example.com", "subject": "Unauthorized Transaction Alert", "content": "Install TeamViewer and share your screen immediately so our agent can cancel a Rs 40,000 debit.", "label": 1, "category": "remote_access_fraud"},
        {"sender": "crypto-airdrop@example.com", "subject": "Exclusive Token Reward", "content": "Claim 5,000 bonus tokens by sending a Rs 2,000 refundable verification deposit first.", "label": 1, "category": "crypto_advance_fee"},
        {"sender": "billing-urgent@example.com", "subject": "Overdue Invoice Legal Action", "content": "Legal arrest warrant will be issued today unless you transfer Rs 15,000 settlement immediately.", "label": 1, "category": "extortion_scam"},
        {"sender": "payroll-update@example.com", "subject": "HR Policy Bonus Claim", "content": "Enter your corporate password and OTP in our external portal within 1 hour to keep your bonus.", "label": 1, "category": "credential_phishing"},
        {"sender": "grant-award@example.com", "subject": "Selected for Research Grant", "content": "You won an unsolicited international grant. Pay Rs 3,000 processing fee to release your cheque.", "label": 1, "category": "advance_fee_fraud"},
        {"sender": "registrar@university.example", "subject": "Semester Registration Deadline", "content": "Please finalize your elective course selection on the student portal before Friday at 5 PM.", "label": 0, "category": "education"},
        {"sender": "engineering@company.example", "subject": "Weekly Sprint Planning Notes", "content": "Attached are the sprint velocity metrics and agenda items for Tuesday morning standup.", "label": 0, "category": "work"},
        {"sender": "careers@company.example", "subject": "Technical Interview Confirmation", "content": "Your video interview is scheduled for Wednesday at 2 PM. No registration or payment is required.", "label": 0, "category": "recruitment"},
        {"sender": "circulation@library.example", "subject": "Due Date Courtesy Notice", "content": "Two borrowed textbooks are due next Monday. Renew them anytime using your library card.", "label": 0, "category": "reminder"},
        {"sender": "events@techconf.example", "subject": "Free Webinar Seat Confirmed", "content": "Thank you for registering for the cybersecurity workshop. Calendar details are included below.", "label": 0, "category": "event"},
        {"sender": "noreply@cloudhost.example", "subject": "Monthly Usage Summary", "content": "Your project remained within the free tier quota this month. No action or payment is needed.", "label": 0, "category": "billing_info"},
        {"sender": "advisor@college.example", "subject": "Capstone Review Feedback", "content": "Good progress on the architecture diagram. Let us discuss the evaluation section on Thursday.", "label": 0, "category": "education"},
        {"sender": "security@bank.example", "subject": "Quarterly Fraud Awareness Bulletin", "content": "Reminder: Never share your OTP, password, or UPI PIN with anyone claiming to be bank staff.", "label": 0, "category": "security_awareness"},
        {"sender": "orders@bookstore.example", "subject": "Order Dispatched", "content": "Your paperback order #7741 has shipped and is expected to arrive within three business days.", "label": 0, "category": "shipping_update"},
        {"sender": "facilities@office.example", "subject": "Scheduled Power Maintenance", "content": "Building B backup generators will be tested this Saturday between 7 AM and 9 AM.", "label": 0, "category": "operations"},
        {"sender": "support@journal.example", "subject": "Manuscript Receipt", "content": "We have received your paper submission and assigned tracking reference MS-2041 for peer review.", "label": 0, "category": "academic"},
        {"sender": "alumni@university.example", "subject": "Annual Homecoming Invitation", "content": "Join fellow graduates next month for the department open house and networking lunch.", "label": 0, "category": "event"},
        {"sender": "it-helpdesk@company.example", "subject": "VPN Certificate Renewal Guide", "content": "Follow the internal IT wiki steps to refresh your VPN profile; IT will never ask for your password.", "label": 0, "category": "it_notice"}
    ]

    return create_dataset("email", samples, reference_corpus)


def prepare_text_dataset(reference_corpus):

    samples = [
        {"content": "Congratulations, you won Rs 7,50,000 in a mega draw! Pay Rs 1,500 processing fee to claim.", "label": 1, "category": "lottery_fraud"},
        {"content": "Hi, please send me the 6-digit OTP you just received so I can release your cashback bonus.", "label": 1, "category": "otp_fraud"},
        {"content": "Deposit Rs 10,000 in our VIP trading group today and get guaranteed Rs 50,000 return tomorrow.", "label": 1, "category": "investment_fraud"},
        {"content": "To confirm your remote data-entry job offer, you must pay a Rs 2,000 refundable security deposit.", "label": 1, "category": "job_fraud"},
        {"content": "Download AnyDesk right now and give me the access code so I can update your banking KYC.", "label": 1, "category": "remote_access_fraud"},
        {"content": "Scan this QR code in your UPI app and enter your PIN to receive your Rs 3,500 refund.", "label": 1, "category": "upi_fraud"},
        {"content": "Your courier contains illegal documents; transfer Rs 25,000 immediately to avoid an arrest warrant.", "label": 1, "category": "digital_arrest_fraud"},
        {"content": "Your debit card will be blocked within 30 minutes. Reply with your CVV and PIN to keep it active.", "label": 1, "category": "credential_phishing"},
        {"content": "Complete 5 simple social media likes daily and deposit Rs 3,000 to unlock your Rs 15,000 wallet.", "label": 1, "category": "task_scam"},
        {"content": "Send Rs 999 advance verification charge via UPI to receive your pre-approved personal loan.", "label": 1, "category": "loan_fee_fraud"},
        {"content": "You won a brand-new smartphone giveaway! Transfer Rs 800 shipping charge to claim your gift.", "label": 1, "category": "prize_scam"},
        {"content": "Approve the payment collect request on your screen right now to credit Rs 5,000 to your account.", "label": 1, "category": "upi_collect_fraud"},
        {"content": "Our weekly project sync starts tomorrow at 10:30 AM in Conference Room 2.", "label": 0, "category": "normal_conversation"},
        {"content": "Never share your OTP, CVV, or UPI PIN with anyone, even if they claim to be from your bank.", "label": 0, "category": "security_awareness"},
        {"content": "I finished writing the unit tests for the authentication module and pushed the branch.", "label": 0, "category": "work"},
        {"content": "Could you bring the printed lab manual and your laptop to tomorrow's workshop?", "label": 0, "category": "normal_conversation"},
        {"content": "The bank advises customers to update KYC only through its official mobile app or local branch.", "label": 0, "category": "security_awareness"},
        {"content": "Your OTP is 651209 for signing in. Do not share this verification code with anyone.", "label": 0, "category": "legitimate_otp"},
        {"content": "Remember that entering a UPI PIN sends money; you never need a PIN to receive funds.", "label": 0, "category": "security_awareness"},
        {"content": "Dinner reservation is confirmed for four people at 8 PM on Saturday.", "label": 0, "category": "normal_conversation"},
        {"content": "Beware of callers threatening parcel seizure or arrest; legitimate agencies never demand instant transfers.", "label": 0, "category": "security_awareness"},
        {"content": "The weather forecast predicts light rain tomorrow afternoon, so carry an umbrella.", "label": 0, "category": "normal_conversation"},
        {"content": "Our HR department confirmed no registration or deposit fee is ever charged to candidates.", "label": 0, "category": "security_awareness"},
        {"content": "Let me know once you reach the station so I can head down to pick you up.", "label": 0, "category": "normal_conversation"},
        {"content": "Your monthly library newsletter and reading recommendations are now available online.", "label": 0, "category": "normal_conversation"}
    ]

    return create_dataset("text", samples, reference_corpus)


def main():

    print("===== INDEPENDENT EVALUATION DATASET GENERATOR =====")

    reference_corpus = load_reference_corpus()
    print("Reference corpus size (train + test + raw + KB):", len(reference_corpus))

    results = [
        prepare_url_dataset(reference_corpus),
        prepare_sms_dataset(reference_corpus),
        prepare_email_dataset(reference_corpus),
        prepare_text_dataset(reference_corpus)
    ]

    datasets = [r[0] for r in results]
    total_removed = sum(r[1] for r in results)

    combined = pd.concat(
        datasets,
        ignore_index=True
    )

    combined.to_csv(
        DATASET_FOLDER / "combined_dataset.csv",
        index=False,
        encoding="utf-8"
    )

    # Verify zero overlap between final evaluation dataset and training/KB corpus
    eval_norms = {normalize_for_overlap(c) for c in combined["content"]}
    remaining_overlap = sorted(eval_norms & reference_corpus)

    overlap_report = {
        "reference_corpus_entries": len(reference_corpus),
        "evaluation_samples": len(combined),
        "overlap_removed_during_generation": total_removed,
        "remaining_overlap_count": len(remaining_overlap),
        "remaining_overlap_samples": remaining_overlap,
        "module_counts": {
            mod: int((combined["input_type"] == mod).sum())
            for mod in ["url", "sms", "email", "text"]
        }
    }

    REPORT_FOLDER.mkdir(parents=True, exist_ok=True)
    (REPORT_FOLDER / "dataset_overlap_report.json").write_text(
        json.dumps(overlap_report, indent=4),
        encoding="utf-8"
    )

    print("\n===== FINAL DATASET REPORT =====")
    print("Total samples:", len(combined))
    print("Scam samples:", int((combined["label"] == 1).sum()))
    print("Legitimate samples:", int((combined["label"] == 0).sum()))
    print("Remaining overlap with training/KB:", len(remaining_overlap))
    print("\nDataset generation completed!")


if __name__ == "__main__":

    main()


import pandas as pd

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_FOLDER = PROJECT_ROOT / "data" / "evaluation"

samples = [
    {
        "query": "My bank account will be blocked unless I update my KYC.",
        "expected_source": "kyc_scams.txt"
    },
    {
        "query": "Someone sent a link asking me to verify my banking identity.",
        "expected_source": "kyc_scams.txt"
    },
    {
        "query": "Enter your UPI PIN to receive cashback.",
        "expected_source": "upi_scams.txt"
    },
    {
        "query": "Scan this QR code to receive money in your bank account.",
        "expected_source": "upi_scams.txt"
    },
    {
        "query": "A caller asked me to share my one-time password.",
        "expected_source": "otp_scams.txt"
    },
    {
        "query": "Share your verification code to unlock your account.",
        "expected_source": "otp_scams.txt"
    },
    {
        "query": "Pay a registration fee to receive your job offer.",
        "expected_source": "job_scams.txt"
    },
    {
        "query": "A recruiter is demanding money before issuing an appointment letter.",
        "expected_source": "job_scams.txt"
    },
    {
        "query": "Pay a delivery fee to release your parcel.",
        "expected_source": "courier_scams.txt"
    },
    {
        "query": "A caller claims my package contains illegal items and demands payment.",
        "expected_source": "courier_scams.txt"
    },
    {
        "query": "You have won a lottery. Pay a processing fee to claim it.",
        "expected_source": "lottery_scams.txt"
    },
    {
        "query": "An unknown person says I won a prize and asks for advance payment.",
        "expected_source": "lottery_scams.txt"
    }
]

    
def main():

    DATASET_FOLDER.mkdir(
        parents=True,


        exist_ok=True
    )

    dataframe = pd.DataFrame(samples)

    dataframe.insert(
        0,
        "id",
        range(1, len(dataframe) + 1)
    )

    output = DATASET_FOLDER / "rag_dataset.csv"

    dataframe.to_csv(output, index=False)

    print("RAG dataset created successfully.")
    print("Total queries:", len(dataframe))
    print("Saved to:", output)


if __name__ == "__main__":

    main()

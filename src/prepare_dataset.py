
import pandas as pd
import re
import os

# STEP 1: Load dataset
file_path = "data/raw/SMSSpamCollection"

df = pd.read_csv(
    file_path,
    sep="\t",
    header=None,
    names=["label", "message"],
    encoding="utf-8"
)

print("Original dataset size:", len(df))

# STEP 2: Remove missing values
df = df.dropna(subset=["label", "message"])

# STEP 3: Remove duplicate messages
df = df.drop_duplicates(
    subset=["label", "message"]
)

# STEP 4: Convert labels
df["label"] = df["label"].str.strip().str.lower()

df["label"] = df["label"].map({
    "ham": "legitimate",
    "spam": "scam"
})

# STEP 5: Remove invalid labels
df = df.dropna(subset=["label"])

# STEP 6: Clean message text
df["clean_message"] = df["message"].apply(
    lambda text: re.sub(
        r"\s+", " ", str(text)
    ).strip().lower()
)

# STEP 7: Create processed folder
os.makedirs("data/processed", exist_ok=True)

# STEP 8: Save processed dataset
output_path = "data/processed/scam_dataset.csv"

df.to_csv(output_path, index=False)

# STEP 9: Display results
print("\nDataset cleaning completed!")

print("\nFinal dataset size:", len(df))

print("\nLabel distribution:")
print(df["label"].value_counts())

print("\nFirst five cleaned records:")
print(df.head())

print("\nSaved successfully at:", output_path)


import matplotlib.pyplot as plt

# Count scam and legitimate messages
label_counts = df["label"].value_counts()

print("\nMessage Category Distribution:")
print(label_counts)

# Create bar chart
plt.figure(figsize=(8, 5))

label_counts.plot(kind="bar")

plt.title("Scam vs Legitimate Messages")
plt.xlabel("Message Category")
plt.ylabel("Number of Messages")

plt.xticks(rotation=0)
plt.tight_layout()

plt.show()

# Calculate message length
df["message_length"] = df["message"].apply(len)

# Average message length
print("\nAverage Message Length:")

print(
    df.groupby("label")["message_length"].mean()
)


from sklearn.model_selection import train_test_split
import os

# Separate messages and labels
X = df["clean_message"]
y = df["label"]

# Split dataset into 80% training and 20% testing
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

# Create training and testing DataFrames
train_df = pd.DataFrame({
    "message": X_train,
    "label": y_train
})

test_df = pd.DataFrame({
    "message": X_test,
    "label": y_test
})

# Create folder
os.makedirs("data/processed", exist_ok=True)

# Save datasets
train_df.to_csv(
    "data/processed/train.csv",
    index=False
)

test_df.to_csv(
    "data/processed/test.csv",
    index=False
)

# Display results
print("\nTRAINING DATA:", len(train_df))
print("TESTING DATA:", len(test_df))

print("\nTraining label distribution:")
print(train_df["label"].value_counts())

print("\nTesting label distribution:")
print(test_df["label"].value_counts())

print("\nTrain-test split completed!")

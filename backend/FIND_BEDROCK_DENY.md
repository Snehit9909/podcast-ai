# Find the policy that is denying Bedrock

Your error says: **"explicit deny in an identity-based policy"**.  
So some **other** policy has a **Deny** for `bedrock:InvokeModelWithResponseStream`. That Deny wins over any Allow.

**Important:** The error shows **assumed-role** (SSO):  
`arn:aws:sts::...:assumed-role/AWSReservedSSO_SK-Sandbox-Limit_.../sagar.r@shellkode.com`  
So when the app runs, it is using the **SSO role** (SK-Sandbox-Limit), **not** the IAM user "sagar". The Deny is on that **SSO permission set**, not on your IAM user. Your IAM user has no Deny, but the app isn’t using that identity unless you run with IAM user credentials (see below).

Your role name: **AWSReservedSSO_SK-Sandbox-Limit_e035b545d55d1fb1** → this is an **IAM Identity Center (SSO)** role.

---

## Step 1: Open the permission set in IAM Identity Center

1. AWS Console → **IAM Identity Center** (search in the top bar).
2. In the left menu: **Permission sets**.
3. Find the permission set that matches **SK-Sandbox-Limit** (or the one used when you sign in and get that role).
4. Click the permission set name to open it.

---

## Step 2: See all attached policies

1. In the permission set, go to the **Permissions** (or **Policies**) section.
2. You will see:
   - **AWS managed** (e.g. AmazonBedrockFullAccess)
   - **Customer managed** and/or **Inline policy**

The **Deny** is almost always in:
- A **customer-managed** policy, or  
- The **inline policy** of this permission set.

---

## Step 3: Find the Deny

For **each** customer-managed policy and the **inline policy**:

1. Open the policy (Edit inline policy, or open the customer-managed policy).
2. Switch to **JSON**.
3. Search for:
   - `"Effect": "Deny"`
   - and `"bedrock"` or `"InvokeModel"` or `"foundation-model"`

You’re looking for something like:

```json
"Effect": "Deny",
"Action": [ "bedrock:InvokeModel*", ... ],
"Resource": [ "arn:aws:bedrock:*::foundation-model/*", ... ]
```

or a Deny on `"Resource": "*"` that includes Bedrock.

---

## Step 4: Remove or change the Deny

**Option A (recommended):** Remove the whole **Statement** that has `"Effect": "Deny"` and Bedrock-related actions. Save the policy.

**Option B:** Remove this permission set from the role and use one that doesn’t have that Deny (if you have another permission set with Bedrock access).

**Option C:** If the policy is shared and you can’t remove the Deny, create a **new** permission set that only has AmazonBedrockFullAccess (and what you need), with **no** policy that Denies Bedrock, and assign that permission set to your account/role instead.

---

## If the role is not from IAM Identity Center

If that role is a normal IAM role (not SSO):

1. **IAM** → **Roles** → search for **SK-Sandbox-Limit** or the role name.
2. Open the role → **Permissions** tab.
3. Open **each** policy (inline and managed) and in JSON search for `"Effect": "Deny"` and `"bedrock"`.
4. Remove the Deny statement (or the policy) and save.

---

## Quick check via CLI (if you use AWS CLI)

```bash
# List policies attached to the permission set (replace PERMISSION_SET_ARN and INSTANCE_ARN)
aws sso-admin list-managed-policies-in-permission-set \
  --instance-arn INSTANCE_ARN \
  --permission-set-arn PERMISSION_SET_ARN
```

Then get each policy document and search for `"Deny"` and `"bedrock"` in the JSON.

---

## Alternative: Run the app as the IAM user "sagar"

Your IAM user has no Deny and has AmazonBedrockFullAccess. To use that identity instead of SSO:

1. **Create access keys** for user **sagar**: IAM → Users → sagar → Security credentials → Create access key.
2. Configure a **named profile** that uses those keys (not SSO):  
   `aws configure --profile sagar-iam` and enter the access key and secret.
3. **Run the app** with that profile so it uses the IAM user:
   - `AWS_PROFILE=sagar-iam python main.py` (or however you start the server), or
   - Export: `export AWS_PROFILE=sagar-iam` then start the app in that shell.

Then the app will use the IAM user "sagar" (no Deny) and Bedrock should work.

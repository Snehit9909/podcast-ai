# Bedrock IAM permissions for this app

## If you see AccessDeniedException

Error example:

```
AccessDeniedException: User ... is not authorized to perform: bedrock:InvokeModelWithResponseStream
on resource: arn:aws:bedrock:::foundation-model/anthropic.claude-haiku-4-5-20251001-v1:0
with an explicit deny in an identity-based policy
```

**Cause:** Your IAM role/user has an **explicit Deny** for `bedrock:InvokeModelWithResponseStream` (or for foundation-model resources). Many sandbox/SSO roles restrict Bedrock to reduce cost or enforce use of inference profiles.

## What to do

Ask your AWS admin to update the role’s policies so that **one** of the following is true:

### Option A – Allow Bedrock invoke (simplest)

Attach a policy that **allows** (and is not overridden by a Deny):

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "bedrock:InvokeModel",
                "bedrock:InvokeModelWithResponseStream"
            ],
            "Resource": [
                "arn:aws:bedrock:*::foundation-model/*",
                "arn:aws:bedrock:*:*:inference-profile/*"
            ]
        }
    ]
}
```

Including `inference-profile/*` allows both direct model and inference-profile (e.g. `global.anthropic.claude-haiku-4-5-20251001-v1:0`) invocations.

### Option B – Keep Deny but allow inference profiles

If the account **must** keep a Deny on foundation models, the Deny should **exclude** requests that use an inference profile, e.g. with a condition like `ArnNotLike` on `bedrock:InferenceProfileArn` (see [Prerequisites for inference profiles](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-prereq.html)).

---

**Role in the error:** `AWSReservedSSO_SK-Sandbox-Limit_e035b545d55d1fb1` — the policy that contains the **Deny** for `bedrock:InvokeModelWithResponseStream` (or for `arn:aws:bedrock:::foundation-model/*`) needs to be changed by your admin.

#!/usr/bin/env bash
# Publish ./site to one public S3 bucket with static website hosting.
# Does not create CloudFront, Route 53, Lambda, logging, or versioning.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUCKET="${LEARNING_LOG_BUCKET:-sumanth2423-daily-learning-log}"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-us-east-1}}"

if [[ "$BUCKET" != *daily-learning-log* ]]; then
  echo "Refusing to sync. Bucket name must contain daily-learning-log (got: $BUCKET)." >&2
  exit 1
fi

if ! aws sts get-caller-identity >/dev/null 2>&1; then
  echo "AWS rejected the credentials in the default profile. Refresh them, then run this script again." >&2
  exit 1
fi

python3 "$ROOT/scripts/build.py"

if ! aws s3api head-bucket --bucket "$BUCKET" >/dev/null 2>&1; then
  if [[ "$REGION" == "us-east-1" ]]; then
    aws s3api create-bucket --bucket "$BUCKET" --region "$REGION" >/dev/null
  else
    aws s3api create-bucket \
      --bucket "$BUCKET" \
      --region "$REGION" \
      --create-bucket-configuration "LocationConstraint=${REGION}" >/dev/null
  fi
  echo "Created bucket ${BUCKET}"
fi

aws s3api put-public-access-block \
  --bucket "$BUCKET" \
  --public-access-block-configuration \
  BlockPublicAcls=false,IgnorePublicAcls=false,BlockPublicPolicy=false,RestrictPublicBuckets=false

aws s3api put-bucket-policy --bucket "$BUCKET" --policy "$(cat <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "PublicReadGetObject",
      "Effect": "Allow",
      "Principal": "*",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::${BUCKET}/*"
    }
  ]
}
EOF
)"

aws s3api put-bucket-website --bucket "$BUCKET" --website-configuration '{
  "IndexDocument": {"Suffix": "index.html"},
  "ErrorDocument": {"Key": "404.html"}
}'

aws s3 sync "$ROOT/site/" "s3://${BUCKET}/" --delete --only-show-errors

echo "Published http://${BUCKET}.s3-website-${REGION}.amazonaws.com"

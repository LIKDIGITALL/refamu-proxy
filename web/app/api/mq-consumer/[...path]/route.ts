import { NextRequest, NextResponse } from 'next/server';

// Use build-time environment variable from next.config.ts
const MQ_CONSUMER_URL = process.env.MQ_CONSUMER_URL || 'http://refamu-rmq-consumer:8081';

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ path: string[] }> }
) {
  const { path } = await params;
  const target = `${MQ_CONSUMER_URL}/${path.join('/')}`;

  console.log('[mq-consumer] URL:', target);
  console.log('[mq-consumer] env MQ_CONSUMER_URL:', process.env.MQ_CONSUMER_URL);

  try {
    const res = await fetch(target, {
      headers: { Accept: 'application/json' },
      cache: 'no-store',
    });
    console.log('[mq-consumer] response status:', res.status);
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch (err) {
    console.log('[mq-consumer] error:', err);
    return NextResponse.json(
      { status: 'error', message: `Consumer inaccessible: ${target}` },
      { status: 502 }
    );
  }
}

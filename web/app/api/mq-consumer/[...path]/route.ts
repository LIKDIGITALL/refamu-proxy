import { NextRequest, NextResponse } from 'next/server';

const MQ_CONSUMER_URL =
  process.env.MQ_CONSUMER_URL ||
  process.env.NEXT_PUBLIC_MQ_CONSUMER_URL ||
  'http://localhost:8081';

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ path: string[] }> }
) {
  const { path } = await params;
  const target = `${MQ_CONSUMER_URL}/${path.join('/')}`;

  try {
    const res = await fetch(target, {
      headers: { Accept: 'application/json' },
      cache: 'no-store',
    });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json(
      { status: 'error', message: `Consumer inaccessible: ${target}` },
      { status: 502 }
    );
  }
}

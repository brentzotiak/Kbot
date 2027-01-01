export default function LandingPage() {
  return (
    <div className="py-20 text-center">
      <h1 className="text-5xl font-bold text-gray-900">KBOT</h1>
      <p className="mt-4 text-xl text-gray-600">AI customer service that learns from your website</p>
      <div className="mt-10">
        <a href="/signup" className="bg-blue-600 text-white px-8 py-3 rounded-lg font-semibold hover:bg-blue-700">Get Started</a>
      </div>
    </div>
  );
}

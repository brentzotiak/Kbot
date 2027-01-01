export default function ChatWidget() {
  return (
    <div className="border rounded-lg p-4 max-w-md">
      <h3 className="font-bold mb-2">Chat Widget Preview</h3>
      <div className="bg-gray-100 p-4 rounded">
        <div className="text-right mb-2">
          <div className="inline-block bg-blue-500 text-white p-2 rounded">Hi! How can I help?</div>
        </div>
        <div className="text-left">
          <div className="inline-block bg-gray-300 p-2 rounded">What are your hours?</div>
        </div>
      </div>
      <input type="text" placeholder="Type a message..." className="w-full mt-2 p-2 border rounded" />
    </div>
  );
}

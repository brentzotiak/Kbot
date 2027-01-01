export default function Settings() {
  return (
    <div className="p-6 max-w-4xl mx-auto">
      <h1 className="text-3xl font-bold mb-6">Widget Settings</h1>
      <div className="bg-white p-6 rounded shadow">
        <div className="mb-4">
          <label className="block font-medium">Primary Color</label>
          <input type="color" className="mt-1" defaultValue="#0066cc" />
        </div>
        <div className="mb-4">
          <label className="block font-medium">Welcome Message</label>
          <input type="text" className="w-full p-2 border rounded" defaultValue="Hi! How can we help?" />
        </div>
        <button className="bg-blue-600 text-white px-4 py-2 rounded">Save Changes</button>
      </div>
    </div>
  );
}

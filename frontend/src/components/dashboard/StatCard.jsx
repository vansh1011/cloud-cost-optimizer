
function StatCard({ title, value, description, icon: Icon }) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-400">{title}</p>
        <Icon size={20} className="text-blue-400" />
      </div>

      <h3 className="text-3xl font-bold text-white mt-4">
        {value}
      </h3>

      <p className="text-xs text-slate-500 mt-2">
        {description}
      </p>
    </div>
  );
}

export default StatCard;

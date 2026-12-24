
function StatCard({ title, value, description, icon: Icon }) {
  return (
    <div className="rounded-xl border border-stone-200 bg-white p-6 shadow-sm transition duration-200 hover:-translate-y-1 hover:shadow-md">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-stone-500">
          {title}
        </p>

        <div className="rounded-lg bg-stone-100 p-2.5">
          <Icon size={20} className="text-stone-700" />
        </div>
      </div>

      <h3 className="mt-5 text-3xl font-semibold tracking-tight text-stone-900">
        {value}
      </h3>

      <p className="mt-2 text-xs text-stone-400">
        {description}
      </p>
    </div>
  );
}

export default StatCard;

import React from "react";

const options = [
  { label: "5 Hours", value: 5 },
  { label: "10 Hours", value: 10 },
  { label: "20 Hours", value: 20 },
  { label: "30 Hours", value: 30 },
];

export default function HorizonSelector({ selected, onChange }) {
  return (
    <div className="bg-white p-4 rounded-lg shadow-sm border border-gray-200 mb-6">
      <div className="flex flex-wrap gap-2 justify-center">
        {options.map((opt) => (
          <button
            key={opt.value}
            onClick={() => onChange(opt.value)}
            className={`px-4 py-2 rounded-lg font-medium text-sm transition-all duration-200 ${
              selected === opt.value
                ? "bg-primary-600 text-white shadow-sm"
                : "bg-gray-100 text-gray-700 hover:bg-gray-200 border border-gray-200"
            }`}
          >
            {opt.label}
          </button>
        ))}
      </div>
    </div>
  );
}





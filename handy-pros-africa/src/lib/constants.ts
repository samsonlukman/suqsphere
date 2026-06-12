// Vocational categories available on SuqSphere Hire

export interface Category {
  id: string;
  name: string;
  icon: string;
  description: string;
  expertCount?: number;
}

export const categories: Category[] = [
  { id: "plumber", name: "Plumber", icon: "Wrench", description: "Pipe repairs, installations, and water systems" },
  { id: "electrician", name: "Electrician", icon: "Zap", description: "Electrical wiring, repairs, and installations" },
  { id: "carpenter", name: "Carpenter", icon: "Hammer", description: "Woodwork, furniture, and fixtures" },
  { id: "mechanic", name: "Mechanic", icon: "Car", description: "Vehicle repairs and maintenance" },
  { id: "ac-technician", name: "AC Technician", icon: "Wind", description: "Air conditioning installation and repairs" },
  { id: "generator-repair", name: "Generator Repair", icon: "Power", description: "Generator servicing and repairs" },
  { id: "painter", name: "Painter", icon: "Paintbrush", description: "Interior and exterior painting" },
  { id: "welder", name: "Welder", icon: "Flame", description: "Metal fabrication and welding" },
  { id: "tailor", name: "Tailor", icon: "Scissors", description: "Custom clothing and alterations" },
  { id: "vulcanizer", name: "Vulcanizer", icon: "Circle", description: "Tire repairs and replacement" },
  { id: "phone-repair", name: "Phone Repair", icon: "Smartphone", description: "Mobile device repairs" },
  { id: "computer-repair", name: "Computer Repair", icon: "Laptop", description: "PC and laptop repairs" },
  { id: "mason", name: "Mason", icon: "Brick", description: "Bricklaying and construction" },
  { id: "tiler", name: "Tiler", icon: "Grid3X3", description: "Floor and wall tiling" },
  { id: "pop-ceiling", name: "POP & Ceiling", icon: "Square", description: "Plaster of Paris and ceiling work" },
  { id: "aluminium-fitter", name: "Aluminium Fitter", icon: "Frame", description: "Aluminium doors and windows" },
];

export const nigerianStates = [
  "Abia", "Adamawa", "Akwa Ibom", "Anambra", "Bauchi", "Bayelsa", "Benue", "Borno",
  "Cross River", "Delta", "Ebonyi", "Edo", "Ekiti", "Enugu", "FCT", "Gombe",
  "Imo", "Jigawa", "Kaduna", "Kano", "Katsina", "Kebbi", "Kogi", "Kwara",
  "Lagos", "Nasarawa", "Niger", "Ogun", "Ondo", "Osun", "Oyo", "Plateau",
  "Rivers", "Sokoto", "Taraba", "Yobe", "Zamfara"
];

export const lagosAreas = [
  "Ikeja", "Lekki", "Victoria Island", "Ikoyi", "Surulere", "Yaba", "Gbagada",
  "Magodo", "Ojodu", "Ogudu", "Maryland", "Ikorodu", "Ajah", "Epe", "Badagry",
  "Apapa", "Festac", "Amuwo-Odofin", "Oshodi", "Mushin", "Isolo", "Egbeda",
  "Alimosho", "Agege", "Ogba"
];

// Практическая работа № 1, вариант 20. Единицы: миллиметры.
// Источник расчётных размеров: отчёт Цвиркун_..._вариант_20.docx.
// Исходные файлы КОМПАС и отчёт этим скриптом не изменяются.

// Вариант 20: Tк = 1,45 с, Mс = 125 Н·м, z = 6.
slots = 6;
axis_distance = 200;
cycle_time = 1.45;
resisting_moment = 125;
pin_diameter = 12;
diametral_clearance = 4;
end_allowance = 2;

// Детали можно сохранять по отдельности: "assembly", "cross", "driver", "base".
part = "assembly";
show_base = true;
show_axes = true;
animate_cycle = false;
cycle_fraction = animate_cycle ? $t : 1/6; // 1/6: середина рабочего хода

// Вспомогательные размеры модели. Не являются измерениями детали преподавателя.
cross_thickness = 10;
driver_thickness = 8;
base_thickness = 8;
cross_bore_diameter = 20;
driver_bore_diameter = 16;
cross_z = 18;
driver_z = 10;
base_z = -8;

step_angle = 360/slots;                    // 60°
half_step = 180/slots;                     // 30°
drive_angle = 180 - step_angle;            // 120°
pin_radius = axis_distance*sin(half_step); // 100 мм
entry_radius = axis_distance*cos(half_step);// 173,205 мм
minimum_radius = axis_distance-pin_radius; // 100 мм
working_travel = entry_radius-minimum_radius;
slot_width = pin_diameter+diametral_clearance; // 16 мм
slot_length = working_travel+pin_diameter+2*end_allowance; // 89,205 мм
slot_inner_end = minimum_radius-pin_diameter/2-end_allowance; // 92 мм
cross_outer_radius = slot_inner_end+slot_length; // 181,205 мм

assert(slots == 6, "Расчётная схема рассчитана на шесть пазов.");
assert(slot_inner_end > cross_bore_diameter/2+10, "Недостаточна перемычка у ступицы.");
assert(slot_width > pin_diameter, "Ширина паза должна превышать диаметр пальца.");

$fn = 96;

// Фаза θ идёт от −60° до +60° во время зацепления.
phase = (cycle_fraction-floor(cycle_fraction))*360;
crank_angle = phase-drive_angle/2;
cross_angle = phase <= drive_angle
    ? -atan2(pin_radius*sin(crank_angle),
             axis_distance-pin_radius*cos(crank_angle))
    : -step_angle/2;

module radial_slot() {
    // Замкнутый внутренний конец и открытый выход на наружный обод.
    hull() {
        translate([minimum_radius,0]) circle(d=slot_width);
        translate([cross_outer_radius+slot_width,0]) circle(d=slot_width);
    }
}

module cross_profile() {
    difference() {
        circle(r=cross_outer_radius);
        circle(d=cross_bore_diameter);
        for (i=[0:slots-1])
            rotate(i*step_angle) radial_slot();
        // Выемки между пазами образуют узнаваемый контур креста.
        for (i=[0:slots-1])
            rotate(i*step_angle+step_angle/2)
                translate([cross_outer_radius+34,0]) circle(r=62);
    }
}

module cross_part() {
    linear_extrude(height=cross_thickness) cross_profile();
}

module driver_profile() {
    difference() {
        union() {
            circle(r=34);
            hull() {
                circle(r=18);
                translate([pin_radius,0]) circle(r=15);
            }
        }
        circle(d=driver_bore_diameter);
    }
}

module driver_part() {
    linear_extrude(height=driver_thickness) driver_profile();
    translate([pin_radius,0,driver_thickness])
        cylinder(d=pin_diameter,h=cross_z+cross_thickness-driver_z-driver_thickness+2);
}

module base_part() {
    x_min = -65;
    x_max = axis_distance+cross_outer_radius+25;
    difference() {
        translate([(x_min+x_max)/2,0,base_thickness/2])
            cube([x_max-x_min,2*(cross_outer_radius+25),base_thickness],center=true);
        translate([0,0,-1]) cylinder(d=driver_bore_diameter,h=base_thickness+2);
        translate([axis_distance,0,-1]) cylinder(d=cross_bore_diameter,h=base_thickness+2);
    }
}

if (part == "cross") {
    cross_part();
} else if (part == "driver") {
    driver_part();
} else if (part == "base") {
    base_part();
} else {
    if (show_base)
        color("Silver") translate([0,0,base_z]) base_part();
    if (show_axes) {
        color("DimGray") translate([0,0,0]) cylinder(d=driver_bore_diameter-0.5,h=driver_z+driver_thickness+1);
        color("DimGray") translate([axis_distance,0,0]) cylinder(d=cross_bore_diameter-0.5,h=cross_z+cross_thickness+1);
    }
    color("Goldenrod") translate([0,0,driver_z]) rotate([0,0,crank_angle]) driver_part();
    color("SteelBlue") translate([axis_distance,0,cross_z])
        rotate([0,0,cross_angle]) cross_part();
}

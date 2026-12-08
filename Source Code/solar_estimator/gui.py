"""Tkinter window for the Solar Output Estimator.

Layout:
    left  = Readings table + entry row (Add / Edit / Delete) + Target Time + Estimate
    right = plot placeholder, over the results area, over a collapsible Calculation steps panel

The GUI only collects raw text and hands it to core.estimate(...); all checking and
all math happen in the core. Errors are shown in red in the window, never in popups.
"""

import dataclasses
import tkinter as tk
from tkinter import filedialog, ttk

from . import core, csvio, steps, units
from .timefmt import format_time, parse_time

ERROR_COLOUR = "#c62828"
WARNING_COLOUR = "#b36b00"
NORMAL_COLOUR = "#000000"
STEPS_COLLAPSED = "\u25b8 Calculation steps"
STEPS_EXPANDED = "\u25be Calculation steps"


class SolarEstimatorApp(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=10)
        self.grid(row=0, column=0, sticky="nsew")
        master.columnconfigure(0, weight=1)
        master.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(0, weight=1)

        self._last_result = None
        self._build_left_panel()
        self._build_right_panel()

    # ------------------------------------------------------------------ layout

    def _build_left_panel(self):
        left = ttk.Frame(self)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)

        heading_row = ttk.Frame(left)
        heading_row.grid(row=0, column=0, sticky="ew")
        ttk.Label(heading_row, text="Readings", font=("TkDefaultFont", 11, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        # The Dataset's unit, chosen once for all Readings (no guessing from magnitude).
        ttk.Label(heading_row, text="Unit").grid(row=0, column=1, padx=(12, 4))
        self.unit_var = tk.StringVar(value=units.UNITS[0])
        self._shown_unit = self.unit_var.get()
        unit_box = ttk.Combobox(
            heading_row, textvariable=self.unit_var, values=units.UNITS,
            state="readonly", width=4,
        )
        unit_box.grid(row=0, column=2)
        unit_box.bind("<<ComboboxSelected>>", self._on_unit_changed)

        # Readings table.
        table_frame = ttk.Frame(left)
        table_frame.grid(row=1, column=0, sticky="nsew", pady=(4, 6))
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.table = ttk.Treeview(
            table_frame, columns=("time", "output"), show="headings", height=12,
            selectmode="browse",
        )
        self.table.heading("time", text="Time (HH:MM)")
        self.table.heading("output", text=self._output_heading())
        self.table.column("time", width=110, anchor="center")
        self.table.column("output", width=110, anchor="e")
        self.table.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.bind("<<TreeviewSelect>>", self._on_row_selected)

        # Inline entry row for adding / editing a Reading.
        entry_row = ttk.Frame(left)
        entry_row.grid(row=2, column=0, sticky="ew")
        ttk.Label(entry_row, text="Time").grid(row=0, column=0, sticky="w")
        self.output_label = ttk.Label(entry_row, text=self._output_heading())
        self.output_label.grid(row=0, column=1, sticky="w")
        self.time_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.time_entry = ttk.Entry(entry_row, textvariable=self.time_var, width=10)
        self.output_entry = ttk.Entry(entry_row, textvariable=self.output_var, width=12)
        self.time_entry.grid(row=1, column=0, padx=(0, 4))
        self.output_entry.grid(row=1, column=1, padx=(0, 4))
        self.output_entry.bind("<Return>", lambda _event: self.add_reading())

        buttons = ttk.Frame(left)
        buttons.grid(row=3, column=0, sticky="w", pady=(4, 0))
        ttk.Button(buttons, text="Add", command=self.add_reading).grid(row=0, column=0)
        ttk.Button(buttons, text="Edit", command=self.edit_reading).grid(row=0, column=1, padx=4)
        ttk.Button(buttons, text="Delete", command=self.delete_reading).grid(row=0, column=2)
        ttk.Button(buttons, text="Load CSV", command=self.load_csv).grid(
            row=1, column=0, pady=(4, 0)
        )
        ttk.Button(buttons, text="Save CSV", command=self.save_csv).grid(
            row=1, column=1, padx=4, pady=(4, 0)
        )

        # Inline message line for problems with the entry row (red, not a popup).
        self.form_message = ttk.Label(left, text="", foreground=ERROR_COLOUR, wraplength=260)
        self.form_message.grid(row=4, column=0, sticky="w", pady=(2, 8))

        # Target Time + Estimate.
        target_row = ttk.Frame(left)
        target_row.grid(row=5, column=0, sticky="ew")
        ttk.Label(target_row, text="Target Time (HH:MM or hours, e.g. 13.5)").grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        self.target_var = tk.StringVar()
        self.target_entry = ttk.Entry(target_row, textvariable=self.target_var, width=10)
        self.target_entry.grid(row=1, column=0, sticky="w", padx=(0, 4))
        # Enter estimates; nothing is recomputed per keystroke.
        self.target_entry.bind("<Return>", lambda _event: self.run_estimate())
        ttk.Button(target_row, text="Estimate", command=self.run_estimate).grid(row=1, column=1)

        self._build_method_controls(left, row=6)

    def _build_method_controls(self, parent, row):
        """Method selector (Linear / Lagrange) and Points selector (Lagrange only)."""
        method_row = ttk.Frame(parent)
        method_row.grid(row=row, column=0, sticky="ew", pady=(8, 0))
        ttk.Label(method_row, text="Method").grid(row=0, column=0, sticky="w")
        ttk.Label(method_row, text="Points").grid(row=0, column=1, sticky="w")
        self.method_var = tk.StringVar(value="Linear")
        self.method_box = ttk.Combobox(
            method_row, textvariable=self.method_var, values=("Linear", "Lagrange"),
            state="readonly", width=10,
        )
        self.method_box.grid(row=1, column=0, padx=(0, 4))
        self.points_var = tk.StringVar(value="4")
        self.points_box = ttk.Combobox(
            method_row, textvariable=self.points_var,
            values=("2", "3", "4", "5", "6", "All"), state="readonly", width=5,
        )
        self.points_box.grid(row=1, column=1)
        self.method_box.bind("<<ComboboxSelected>>", self._on_method_changed)
        self._on_method_changed()

    def _on_method_changed(self, _event=None):
        """Points only matter for Lagrange, so grey them out for Linear."""
        if self.method_var.get() == "Lagrange":
            self.points_box.configure(state="readonly")
        else:
            self.points_box.configure(state="disabled")

    def _build_right_panel(self):
        right = ttk.Frame(self)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=3)
        right.rowconfigure(2, weight=2)

        # Plot of Readings, curve and Estimate (#5), drawn into self.plot_frame.
        self.plot_frame = ttk.LabelFrame(right, text="Plot", padding=6)
        self.plot_frame.grid(row=0, column=0, sticky="nsew")
        self.plot = self._build_plot()

        # Results area: the Estimate and Readings Used, or an error in red.
        results_frame = ttk.LabelFrame(right, text="Result", padding=6)
        results_frame.grid(row=1, column=0, sticky="ew", pady=8)
        self.results_label = ttk.Label(
            results_frame, text="Add Readings, enter a Target Time, then press Estimate.",
            justify="left", wraplength=480,
        )
        self.results_label.pack(anchor="w")

        # Calculation steps (#6): a toggle button over a read-only text box, collapsed
        # by default. Filled from Result.steps after each Estimate.
        steps_frame = ttk.Frame(right)
        steps_frame.grid(row=2, column=0, sticky="nsew")
        steps_frame.columnconfigure(0, weight=1)
        steps_frame.rowconfigure(1, weight=1)
        self.steps_toggle = ttk.Button(
            steps_frame, text=STEPS_COLLAPSED, command=self.toggle_steps
        )
        self.steps_toggle.grid(row=0, column=0, sticky="w")
        self.steps_body = ttk.Frame(steps_frame)
        self.steps_body.columnconfigure(0, weight=1)
        self.steps_body.rowconfigure(0, weight=1)
        self.steps_text = tk.Text(
            self.steps_body, height=10, wrap="none", state="disabled",
            font="TkFixedFont",  # monospace, so formulas line up
        )
        steps_scroll_y = ttk.Scrollbar(
            self.steps_body, orient="vertical", command=self.steps_text.yview
        )
        steps_scroll_x = ttk.Scrollbar(
            self.steps_body, orient="horizontal", command=self.steps_text.xview
        )
        self.steps_text.configure(
            yscrollcommand=steps_scroll_y.set, xscrollcommand=steps_scroll_x.set
        )
        self.steps_text.grid(row=0, column=0, sticky="nsew")
        steps_scroll_y.grid(row=0, column=1, sticky="ns")
        steps_scroll_x.grid(row=1, column=0, sticky="ew")
        self._steps_open = False  # body is gridded only while open

    # ------------------------------------------------------- calculation steps

    def toggle_steps(self):
        """Show or hide the Calculation steps text box."""
        self._steps_open = not self._steps_open
        if self._steps_open:
            self.steps_body.grid(row=1, column=0, sticky="nsew", pady=(4, 0))
            self.steps_toggle.configure(text=STEPS_EXPANDED)
        else:
            self.steps_body.grid_remove()
            self.steps_toggle.configure(text=STEPS_COLLAPSED)

    def _show_steps(self, lines):
        """Replace the Calculation steps text with the given lines (empty clears it)."""
        self.steps_text.configure(state="normal")
        self.steps_text.delete("1.0", "end")
        self.steps_text.insert("1.0", "\n".join(lines))
        self.steps_text.configure(state="disabled")

    def _build_plot(self):
        """Embed the matplotlib plot, or a note if matplotlib isn't installed.

        plot.py is imported here, not at the top, so the app still runs without it.
        """
        try:
            from .plot import ResultPlot
        except ImportError:
            ttk.Label(
                self.plot_frame,
                text="Install matplotlib to see the plot: pip install matplotlib",
                foreground="#777777",
            ).pack(expand=True)
            return None
        return ResultPlot(self.plot_frame)

    def _update_plot(self, result):
        """Redraw the plot for this Result; a refused Result shows the Readings only."""
        if self.plot is None:
            return
        # A refused Result has no Dataset unit of its own, so use the chosen one.
        unit = self.unit_var.get() if result.error else result.unit
        try:
            readings = core.parse_readings(self.readings_raw(), unit)
        except ValueError:
            readings = []
        if result.error:
            self.plot.clear(readings, unit)
        else:
            self.plot.show(result, readings)

    # ------------------------------------------------------------------- unit

    def _output_heading(self):
        return f"Output ({self.unit_var.get()})"

    def _on_unit_changed(self, _event=None):
        """Re-display the Dataset's outputs in the newly chosen unit (same power)."""
        old_unit, new_unit = self._shown_unit, self.unit_var.get()
        if old_unit == new_unit:
            return
        for row in self.table.get_children():
            raw_time, raw_output = self.table.item(row, "values")
            watts = units.to_watts(raw_output, old_unit)
            self.table.item(
                row, values=(raw_time, units.format_number(units.from_watts(watts, new_unit)))
            )
        self._shown_unit = new_unit
        self.table.heading("output", text=self._output_heading())
        self.output_label.configure(text=self._output_heading())
        self._on_row_selected()
        # Re-show the last Estimate in the new unit (values are stored in watts).
        if self._last_result is not None and not self._last_result.error:
            reshown = dataclasses.replace(self._last_result, unit=new_unit)
            reshown.steps = steps.describe(reshown)  # steps are written in the unit
            self.show_result(reshown)

    # --------------------------------------------------------- Readings table

    def _entry_values(self):
        """Return the (time, output) typed in the entry row, or None after showing an error.

        The time is returned as HH:MM even if it was typed as decimal hours.
        """
        raw_time = self.time_var.get().strip()
        raw_output = self.output_var.get().strip()
        try:
            core.parse_readings([(raw_time, raw_output)], self.unit_var.get())
        except ValueError as exc:
            self.form_message.configure(text=str(exc).replace("Reading 1: ", ""))
            return None
        self.form_message.configure(text="")
        return format_time(parse_time(raw_time)), raw_output

    def _clear_entry_row(self):
        self.time_var.set("")
        self.output_var.set("")
        self.time_entry.focus_set()

    def _on_row_selected(self, _event=None):
        selected = self.table.selection()
        if selected:
            raw_time, raw_output = self.table.item(selected[0], "values")
            self.time_var.set(raw_time)
            self.output_var.set(raw_output)

    def add_reading(self):
        values = self._entry_values()
        if values is None:
            return
        self.table.insert("", "end", values=values)
        self.table.selection_remove(self.table.selection())
        self._clear_entry_row()

    def edit_reading(self):
        selected = self.table.selection()
        if not selected:
            self.form_message.configure(text="Select a Reading in the table to edit.")
            return
        values = self._entry_values()
        if values is None:
            return
        self.table.item(selected[0], values=values)

    def delete_reading(self):
        selected = self.table.selection()
        if not selected:
            self.form_message.configure(text="Select a Reading in the table to delete.")
            return
        self.table.delete(selected[0])
        self.form_message.configure(text="")
        self._clear_entry_row()

    def readings_raw(self):
        """All Readings in the table as raw (time, output) text pairs."""
        return [tuple(self.table.item(row, "values")) for row in self.table.get_children()]

    # -------------------------------------------------------------------- CSV

    _CSV_TYPES = [("CSV files", "*.csv"), ("All files", "*.*")]

    def _show_error(self, message):
        """Show a problem in the results area in red (never a popup)."""
        self.show_result(core.Result(
            estimate=None, target_minutes=None, readings_used=[], method="linear",
            error=message,
        ))

    def load_csv(self):
        """Replace the table with a Dataset from a CSV file; its header sets the unit."""
        path = filedialog.askopenfilename(title="Load Dataset", filetypes=self._CSV_TYPES)
        if not path:
            return
        try:
            rows, unit = csvio.load_dataset(path)
        except (OSError, UnicodeDecodeError) as exc:
            self._show_error(f"Could not read {path}: {exc}")
            return
        except ValueError as exc:
            self._show_error(f"Could not load {path}:\n{exc}")
            return
        self.table.delete(*self.table.get_children())
        for raw_time, raw_output in rows:
            self.table.insert("", "end", values=(raw_time, raw_output))
        self.unit_var.set(unit)
        self._shown_unit = unit
        self.table.heading("output", text=self._output_heading())
        self.output_label.configure(text=self._output_heading())
        self.form_message.configure(text="")
        self._last_result = None
        self.results_label.configure(
            text=f"Loaded {len(rows)} Readings ({unit}) from {path}.",
            foreground=NORMAL_COLOUR,
        )
        if hasattr(self, "warnings_label"):
            self.warnings_label.configure(text="")

    def save_csv(self):
        """Write the table to a CSV file in the current unit."""
        path = filedialog.asksaveasfilename(
            title="Save Dataset", defaultextension=".csv", filetypes=self._CSV_TYPES
        )
        if not path:
            return
        try:
            csvio.save_dataset(path, self.readings_raw(), self.unit_var.get())
        except (OSError, ValueError) as exc:
            self._show_error(f"Could not save {path}: {exc}")
            return
        self.results_label.configure(
            text=f"Saved {len(self.readings_raw())} Readings to {path}.",
            foreground=NORMAL_COLOUR,
        )

    # --------------------------------------------------------------- estimate

    def run_estimate(self):
        result = core.estimate(
            self.readings_raw(), self.target_var.get(),
            method=self.method_var.get().lower(), points=self.points_var.get(),
            unit=self.unit_var.get(),
        )
        self.show_result(result)

    @staticmethod
    def _method_label(result):
        """E.g. "Linear", or "Lagrange, 4 points" (the number actually used)."""
        if result.method == "lagrange":
            if result.exact_match:
                return "Lagrange"
            return f"Lagrange, {len(result.readings_used)} points"
        return result.method.capitalize()

    def show_result(self, result):
        """Show the Result: refusals in red, the Estimate in black, warnings in amber."""
        self._last_result = result
        self._update_plot(result)
        # Warnings get their own amber label under the main results label.
        if not hasattr(self, "warnings_label"):
            self.warnings_label = ttk.Label(
                self.results_label.master, text="", foreground=WARNING_COLOUR,
                justify="left", wraplength=480,
            )
            self.warnings_label.pack(anchor="w")
        if result.error:
            self.results_label.configure(text=result.error, foreground=ERROR_COLOUR)
            self.warnings_label.configure(text="")
            self._show_steps([])
            return
        unit = result.unit
        lines = [
            f"Estimate ({self._method_label(result)}): "
            f"{units.format_output(result.estimate, unit)} "
            f"at {format_time(result.target_minutes)}"
        ]
        if result.exact_match:
            lines[0] += " (exact match)"
        lines.append("Readings Used:")
        for reading in result.readings_used:
            lines.append(
                f"  {format_time(reading.minutes)} – {units.format_output(reading.watts, unit)}"
            )
        self.results_label.configure(text="\n".join(lines), foreground=NORMAL_COLOUR)
        self.warnings_label.configure(
            text="\n".join(f"Warning: {warning}" for warning in result.warnings)
        )
        self._show_steps(result.steps)

def run():
    root = tk.Tk()
    root.title("Solar Output Estimator")
    root.minsize(820, 520)
    SolarEstimatorApp(root)
    root.mainloop()
